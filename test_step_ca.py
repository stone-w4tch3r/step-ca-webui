#!/usr/bin/env python3
"""
Test script to verify Step-CA connectivity and status
"""
import asyncio
import httpx
import subprocess
import sys

async def test_step_ca_connectivity():
    """Test Step-CA connectivity on port 443"""
    print("Testing Step-CA connectivity...")
    
    # Test HTTP endpoints
    endpoints = [
        "https://localhost:443/health",
        "http://localhost:443/health",
        "https://localhost:443/roots.pem",
        "http://localhost:443/roots.pem"
    ]
    
    async with httpx.AsyncClient(verify=False, timeout=10.0) as client:
        for endpoint in endpoints:
            try:
                print(f"Testing {endpoint}...")
                response = await client.get(endpoint)
                print(f"  ✓ Status: {response.status_code}")
                if response.status_code == 200:
                    content_preview = response.text[:200] if len(response.text) > 200 else response.text
                    print(f"  ✓ Response preview: {content_preview}")
                    return True
            except Exception as e:
                print(f"  ✗ Failed: {str(e)}")
    
    return False

def test_step_cli():
    """Test Step CLI availability and CA health"""
    print("\nTesting Step CLI...")
    
    try:
        # Test step command availability
        result = subprocess.run(['step', 'version'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print(f"  ✓ Step CLI version: {result.stdout.strip()}")
        else:
            print(f"  ✗ Step CLI not available: {result.stderr}")
            return False
    except Exception as e:
        print(f"  ✗ Step CLI error: {str(e)}")
        return False
    
    try:
        # Test CA health
        result = subprocess.run(['step', 'ca', 'health'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print(f"  ✓ CA Health: {result.stdout.strip()}")
            return True
        else:
            print(f"  ✗ CA Health failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"  ✗ CA Health error: {str(e)}")
        return False

def check_step_ca_process():
    """Check if Step-CA process is running"""
    print("\nChecking Step-CA process...")
    
    try:
        result = subprocess.run(['pgrep', '-f', 'step-ca'], capture_output=True, text=True)
        if result.returncode == 0:
            pids = result.stdout.strip().split('\n')
            print(f"  ✓ Step-CA processes found: {pids}")
            return True
        else:
            print("  ✗ No Step-CA processes found")
            return False
    except Exception as e:
        print(f"  ✗ Process check error: {str(e)}")
        return False

def check_port_443():
    """Check if port 443 is in use"""
    print("\nChecking port 443...")
    
    try:
        result = subprocess.run(['netstat', '-tlnp'], capture_output=True, text=True)
        if ':443 ' in result.stdout:
            lines = [line for line in result.stdout.split('\n') if ':443 ' in line]
            for line in lines:
                print(f"  ✓ Port 443 in use: {line.strip()}")
            return True
        else:
            print("  ✗ Port 443 not in use")
            return False
    except Exception as e:
        print(f"  ✗ Port check error: {str(e)}")
        return False

async def main():
    """Main test function"""
    print("Step-CA Connectivity Test")
    print("=" * 50)
    
    # Run all tests
    http_ok = await test_step_ca_connectivity()
    cli_ok = test_step_cli()
    process_ok = check_step_ca_process()
    port_ok = check_port_443()
    
    print("\n" + "=" * 50)
    print("Test Results Summary:")
    print(f"HTTP Connectivity: {'✓' if http_ok else '✗'}")
    print(f"Step CLI: {'✓' if cli_ok else '✗'}")
    print(f"Step-CA Process: {'✓' if process_ok else '✗'}")
    print(f"Port 443: {'✓' if port_ok else '✗'}")
    
    if all([http_ok, cli_ok, process_ok, port_ok]):
        print("\n🎉 All tests passed! Step-CA is running correctly.")
        return 0
    else:
        print("\n❌ Some tests failed. Step-CA may not be running or configured correctly.")
        print("\nTo start Step-CA, try:")
        print("sudo step-ca $(step path)/config/ca.json")
        return 1

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
