// React Components for Step-CA WebUI
const { useState, useEffect, createElement: h } = React;
const { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } = Recharts;
const { Shield, AlertTriangle, CheckCircle, Clock, Download, RefreshCw } = lucideReact;

// Certificate Status Chart Component
const CertificateStatusChart = ({ certificates = [] }) => {
  const [data, setData] = useState([]);
  
  useEffect(() => {
    const statusCounts = certificates.reduce((acc, cert) => {
      const status = cert.status || 'unknown';
      acc[status] = (acc[status] || 0) + 1;
      return acc;
    }, {});
    
    const chartData = Object.entries(statusCounts).map(([status, count]) => ({
      name: status.charAt(0).toUpperCase() + status.slice(1),
      value: count,
      color: getStatusColor(status)
    }));
    
    setData(chartData);
  }, [certificates]);
  
  const getStatusColor = (status) => {
    const colors = {
      valid: '#10b981',
      expired: '#ef4444',
      revoked: '#f59e0b',
      pending: '#6366f1'
    };
    return colors[status] || '#6b7280';
  };
  
  return h('div', { className: 'react-card' },
    h('div', { className: 'react-card-header' },
      h(Shield, { size: 20, className: 'icon' }),
      h('div', null,
        h('h3', { className: 'react-card-title' }, 'Certificate Status Distribution'),
        h('p', { className: 'react-card-subtitle' }, 'Overview of certificate states')
      )
    ),
    h('div', { className: 'react-card-body' },
      h(ResponsiveContainer, { width: '100%', height: 300 },
        h(PieChart, null,
          h(Pie, {
            data: data,
            cx: '50%',
            cy: '50%',
            outerRadius: 100,
            dataKey: 'value',
            label: ({ name, value }) => `${name}: ${value}`
          },
            data.map((entry, index) =>
              h(Cell, { key: `cell-${index}`, fill: entry.color })
            )
          ),
          h(Tooltip)
        )
      )
    )
  );
};

// Certificate Expiry Timeline Component
const CertificateExpiryTimeline = ({ certificates = [] }) => {
  const [timelineData, setTimelineData] = useState([]);
  
  useEffect(() => {
    const now = new Date();
    const ranges = [
      { label: 'Expired', days: -1, color: '#ef4444' },
      { label: '< 7 days', days: 7, color: '#f59e0b' },
      { label: '< 30 days', days: 30, color: '#eab308' },
      { label: '< 90 days', days: 90, color: '#10b981' },
      { label: '> 90 days', days: Infinity, color: '#6366f1' }
    ];
    
    const data = ranges.map(range => {
      const count = certificates.filter(cert => {
        if (!cert.not_after) return false;
        const expiryDate = new Date(cert.not_after);
        const daysUntilExpiry = Math.ceil((expiryDate - now) / (1000 * 60 * 60 * 24));
        
        if (range.days === -1) return daysUntilExpiry < 0;
        if (range.days === Infinity) return daysUntilExpiry >= 90;
        return daysUntilExpiry >= 0 && daysUntilExpiry < range.days;
      }).length;
      
      return {
        name: range.label,
        count: count,
        color: range.color
      };
    });
    
    setTimelineData(data);
  }, [certificates]);
  
  return h('div', { className: 'react-card' },
    h('div', { className: 'react-card-header' },
      h(Clock, { size: 20, className: 'icon' }),
      h('div', null,
        h('h3', { className: 'react-card-title' }, 'Certificate Expiry Timeline'),
        h('p', { className: 'react-card-subtitle' }, 'Certificates by expiration timeframe')
      )
    ),
    h('div', { className: 'react-card-body' },
      h(ResponsiveContainer, { width: '100%', height: 300 },
        h(BarChart, { data: timelineData },
          h(CartesianGrid, { strokeDasharray: '3 3' }),
          h(XAxis, { dataKey: 'name' }),
          h(YAxis),
          h(Tooltip),
          h(Bar, { dataKey: 'count', fill: '#6366f1' },
            timelineData.map((entry, index) =>
              h(Cell, { key: `cell-${index}`, fill: entry.color })
            )
          )
        )
      )
    )
  );
};

// Quick Actions Component
const QuickActions = ({ onRefresh, onGenerate, onDownloadRoot }) => {
  const [loading, setLoading] = useState({});
  
  const handleAction = async (action, callback) => {
    setLoading(prev => ({ ...prev, [action]: true }));
    try {
      await callback();
    } finally {
      setLoading(prev => ({ ...prev, [action]: false }));
    }
  };
  
  const actions = [
    {
      id: 'refresh',
      label: 'Refresh Certificates',
      icon: RefreshCw,
      onClick: onRefresh,
      variant: 'btn-react-primary'
    },
    {
      id: 'generate',
      label: 'Generate Certificate',
      icon: Shield,
      onClick: onGenerate,
      variant: 'btn-react-secondary'
    },
    {
      id: 'download',
      label: 'Download Root CA',
      icon: Download,
      onClick: onDownloadRoot,
      variant: 'btn-react-ghost'
    }
  ];
  
  return h('div', { className: 'react-card' },
    h('div', { className: 'react-card-header' },
      h('div', null,
        h('h3', { className: 'react-card-title' }, 'Quick Actions'),
        h('p', { className: 'react-card-subtitle' }, 'Common certificate operations')
      )
    ),
    h('div', { className: 'react-card-body' },
      h('div', { 
        style: { 
          display: 'grid', 
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', 
          gap: '12px' 
        } 
      },
        ...actions.map(action =>
          h('button', {
            key: action.id,
            className: `btn-react ${action.variant}`,
            onClick: () => handleAction(action.id, action.onClick),
            disabled: loading[action.id],
            style: { 
              display: 'flex', 
              alignItems: 'center', 
              gap: '8px',
              justifyContent: 'center'
            }
          },
            h(action.icon, { size: 16 }),
            loading[action.id] ? 'Loading...' : action.label
          )
        )
      )
    )
  );
};

// Certificate Stats Component
const CertificateStats = ({ certificates = [] }) => {
  const [stats, setStats] = useState({
    total: 0,
    valid: 0,
    expired: 0,
    expiringSoon: 0
  });
  
  useEffect(() => {
    const now = new Date();
    const sevenDaysFromNow = new Date(now.getTime() + 7 * 24 * 60 * 60 * 1000);
    
    const newStats = certificates.reduce((acc, cert) => {
      acc.total++;
      
      if (cert.not_after) {
        const expiryDate = new Date(cert.not_after);
        if (expiryDate < now) {
          acc.expired++;
        } else if (expiryDate < sevenDaysFromNow) {
          acc.expiringSoon++;
        } else {
          acc.valid++;
        }
      }
      
      return acc;
    }, { total: 0, valid: 0, expired: 0, expiringSoon: 0 });
    
    setStats(newStats);
  }, [certificates]);
  
  const statItems = [
    { label: 'Total Certificates', value: stats.total, icon: Shield, color: 'text-slate-600' },
    { label: 'Valid', value: stats.valid, icon: CheckCircle, color: 'text-green-600' },
    { label: 'Expiring Soon', value: stats.expiringSoon, icon: AlertTriangle, color: 'text-yellow-600' },
    { label: 'Expired', value: stats.expired, icon: AlertTriangle, color: 'text-red-600' }
  ];
  
  return h('div', { 
    style: { 
      display: 'grid', 
      gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', 
      gap: '16px',
      marginBottom: '24px'
    } 
  },
    ...statItems.map((item, index) =>
      h('div', { key: index, className: 'react-card' },
        h('div', { className: 'react-card-body' },
          h('div', { style: { display: 'flex', alignItems: 'center', gap: '12px' } },
            h(item.icon, { size: 24, className: item.color }),
            h('div', null,
              h('div', { 
                style: { 
                  fontSize: '2rem', 
                  fontWeight: '700', 
                  lineHeight: '1',
                  color: 'var(--slate-900)'
                } 
              }, item.value),
              h('div', { 
                style: { 
                  fontSize: '0.875rem', 
                  color: 'var(--slate-600)',
                  marginTop: '4px'
                } 
              }, item.label)
            )
          )
        )
      )
    )
  );
};

// Main Dashboard Component
const CertificateDashboard = ({ apiEndpoint = '/api/certificates' }) => {
  const [certificates, setCertificates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const fetchCertificates = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await fetch(`${apiEndpoint}?preview=false`);
      if (!response.ok) throw new Error('Failed to fetch certificates');
      const data = await response.json();
      setCertificates(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message);
      setCertificates([]);
    } finally {
      setLoading(false);
    }
  };
  
  useEffect(() => {
    fetchCertificates();
  }, []);
  
  const handleGenerate = () => {
    window.location.href = '/certificates/generate';
  };
  
  const handleDownloadRoot = async () => {
    try {
      const response = await fetch('/api/ca/root');
      if (!response.ok) throw new Error('Failed to download root certificate');
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'root_ca.crt';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert('Error downloading root certificate: ' + err.message);
    }
  };
  
  if (loading) {
    return h('div', { className: 'react-card' },
      h('div', { className: 'react-card-body', style: { textAlign: 'center', padding: '48px' } },
        h('div', { style: { fontSize: '1.125rem', color: 'var(--slate-600)' } }, 'Loading certificates...')
      )
    );
  }
  
  if (error) {
    return h('div', { className: 'alert-react alert-react-error' },
      h(AlertTriangle, { size: 20 }),
      h('div', null,
        h('strong', null, 'Error loading certificates'),
        h('p', null, error)
      )
    );
  }
  
  return h('div', null,
    h(CertificateStats, { certificates }),
    h('div', { 
      style: { 
        display: 'grid', 
        gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', 
        gap: '24px',
        marginBottom: '24px'
      } 
    },
      h(CertificateStatusChart, { certificates }),
      h(CertificateExpiryTimeline, { certificates })
    ),
    h(QuickActions, { 
      onRefresh: fetchCertificates,
      onGenerate: handleGenerate,
      onDownloadRoot: handleDownloadRoot
    })
  );
};

// Component mounting utility
window.StepCAComponents = {
  CertificateDashboard,
  CertificateStatusChart,
  CertificateExpiryTimeline,
  QuickActions,
  CertificateStats
};

// Auto-mount components
document.addEventListener('DOMContentLoaded', () => {
  // Mount dashboard component if container exists
  const dashboardContainer = document.getElementById('react-dashboard');
  if (dashboardContainer) {
    ReactDOM.render(
      React.createElement(CertificateDashboard),
      dashboardContainer
    );
  }
});
