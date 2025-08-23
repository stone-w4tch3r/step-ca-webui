"""
Operation Lock Manager for preventing simultaneous certificate operations.
"""

import asyncio
import threading
import time
from typing import Dict, Optional, Set
from enum import Enum
from dataclasses import dataclass
from contextlib import asynccontextmanager, contextmanager


class OperationType(Enum):
    """Types of operations that can be locked."""
    CERTIFICATE_GENERATION = "cert_generation"
    CERTIFICATE_REVOCATION = "cert_revocation" 
    CERTIFICATE_RENEWAL = "cert_renewal"
    CSR_SIGNING = "csr_signing"
    EAB_CREATION = "eab_creation"
    CA_OPERATIONS = "ca_operations"


@dataclass
class OperationLock:
    """Represents an active operation lock."""
    operation_type: OperationType
    resource_id: Optional[str]
    started_at: float
    thread_id: int
    trace_id: Optional[str] = None


class OperationLockManager:
    """
    Manages operation locks to prevent simultaneous conflicting operations.
    
    Features:
    - Per-resource locking (e.g., specific certificate serial numbers)
    - Global operation type locking for CA-wide operations
    - Timeout handling for stuck operations
    - Thread-safe and async-safe
    """
    
    def __init__(self, default_timeout: float = 300.0):
        self.default_timeout = default_timeout
        self._locks: Dict[str, OperationLock] = {}
        self._lock = threading.RLock()
        self._async_lock = asyncio.Lock()
        
        # Define conflicting operation groups
        self._conflict_groups = {
            OperationType.CA_OPERATIONS: {
                OperationType.CERTIFICATE_GENERATION,
                OperationType.CERTIFICATE_REVOCATION,
                OperationType.CERTIFICATE_RENEWAL,
                OperationType.CSR_SIGNING,
                OperationType.EAB_CREATION,
            }
        }
    
    def _get_lock_key(self, operation_type: OperationType, resource_id: Optional[str] = None) -> str:
        """Generate a unique lock key for the operation."""
        if resource_id:
            return f"{operation_type.value}:{resource_id}"
        return operation_type.value
    
    def _cleanup_expired_locks(self) -> None:
        """Remove expired locks based on timeout."""
        current_time = time.time()
        expired_keys = []
        
        for key, lock in self._locks.items():
            if current_time - lock.started_at > self.default_timeout:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self._locks[key]
    
    def _check_conflicts(self, operation_type: OperationType, resource_id: Optional[str] = None) -> Optional[OperationLock]:
        """Check if the operation conflicts with existing locks."""
        self._cleanup_expired_locks()
        
        # Check direct lock on the same resource
        lock_key = self._get_lock_key(operation_type, resource_id)
        if lock_key in self._locks:
            return self._locks[lock_key]
        
        # Check for conflicting operation types
        for conflict_type, conflicting_ops in self._conflict_groups.items():
            if operation_type in conflicting_ops:
                # Check if the conflicting operation type is locked
                conflict_key = self._get_lock_key(conflict_type)
                if conflict_key in self._locks:
                    return self._locks[conflict_key]
            elif operation_type == conflict_type:
                # This is a global operation, check if any conflicting ops are active
                for conflicting_op in conflicting_ops:
                    for key, lock in self._locks.items():
                        if lock.operation_type == conflicting_op:
                            return lock
        
        return None
    
    @contextmanager
    def acquire_lock(self, operation_type: OperationType, resource_id: Optional[str] = None, 
                     trace_id: Optional[str] = None, timeout: Optional[float] = None):
        """
        Synchronous context manager for acquiring operation locks.
        
        Args:
            operation_type: Type of operation to lock
            resource_id: Optional specific resource identifier
            trace_id: Optional trace ID for logging
            timeout: Optional timeout override
            
        Raises:
            RuntimeError: If lock cannot be acquired due to conflicts
            TimeoutError: If lock acquisition times out
        """
        lock_timeout = timeout or self.default_timeout
        start_time = time.time()
        lock_key = self._get_lock_key(operation_type, resource_id)
        
        with self._lock:
            # Check for conflicts
            conflicting_lock = self._check_conflicts(operation_type, resource_id)
            if conflicting_lock:
                raise RuntimeError(
                    f"Operation {operation_type.value} conflicts with active "
                    f"{conflicting_lock.operation_type.value} operation "
                    f"(started {time.time() - conflicting_lock.started_at:.1f}s ago)"
                )
            
            # Acquire the lock
            operation_lock = OperationLock(
                operation_type=operation_type,
                resource_id=resource_id,
                started_at=time.time(),
                thread_id=threading.get_ident(),
                trace_id=trace_id
            )
            self._locks[lock_key] = operation_lock
        
        try:
            yield operation_lock
        finally:
            with self._lock:
                if lock_key in self._locks:
                    del self._locks[lock_key]
    
    @asynccontextmanager
    async def acquire_lock_async(self, operation_type: OperationType, resource_id: Optional[str] = None,
                                 trace_id: Optional[str] = None, timeout: Optional[float] = None):
        """
        Asynchronous context manager for acquiring operation locks.
        
        Args:
            operation_type: Type of operation to lock
            resource_id: Optional specific resource identifier  
            trace_id: Optional trace ID for logging
            timeout: Optional timeout override
            
        Raises:
            RuntimeError: If lock cannot be acquired due to conflicts
            TimeoutError: If lock acquisition times out
        """
        lock_timeout = timeout or self.default_timeout
        start_time = time.time()
        lock_key = self._get_lock_key(operation_type, resource_id)
        
        async with self._async_lock:
            # Check for conflicts
            conflicting_lock = self._check_conflicts(operation_type, resource_id)
            if conflicting_lock:
                raise RuntimeError(
                    f"Operation {operation_type.value} conflicts with active "
                    f"{conflicting_lock.operation_type.value} operation "
                    f"(started {time.time() - conflicting_lock.started_at:.1f}s ago)"
                )
            
            # Acquire the lock
            operation_lock = OperationLock(
                operation_type=operation_type,
                resource_id=resource_id,
                started_at=time.time(),
                thread_id=threading.get_ident(),
                trace_id=trace_id
            )
            self._locks[lock_key] = operation_lock
        
        try:
            yield operation_lock
        finally:
            async with self._async_lock:
                if lock_key in self._locks:
                    del self._locks[lock_key]
    
    def get_active_operations(self) -> Dict[str, OperationLock]:
        """Get all currently active operations."""
        with self._lock:
            self._cleanup_expired_locks()
            return self._locks.copy()
    
    def force_release_lock(self, operation_type: OperationType, resource_id: Optional[str] = None) -> bool:
        """Force release a specific lock. Use with caution."""
        lock_key = self._get_lock_key(operation_type, resource_id)
        with self._lock:
            if lock_key in self._locks:
                del self._locks[lock_key]
                return True
            return False
    
    def clear_all_locks(self) -> int:
        """Clear all locks. Use with caution."""
        with self._lock:
            count = len(self._locks)
            self._locks.clear()
            return count


# Global instance
operation_lock_manager = OperationLockManager()
