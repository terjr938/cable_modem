import React, { useState, useEffect } from 'react';
import Papa from 'papaparse';
import {
  AppBar,
  Toolbar,
  Typography,
  Container,
  Paper,
  Box,
  CircularProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  IconButton,
  Chip
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ZAxis
} from 'recharts';

function getFilename(timestamp, status) {
  // timestamp format: "2026-04-20 21:36:20"
  // Needs to become: "20260420_213620"
  const formatted = timestamp.replace(/-/g, '').replace(' ', '_').replace(/:/g, '');
  if (status === 0 || status === '0') {
    return `CableInfo_OFFLINE_${formatted}.txt`;
  }
  return `CableInfo_${formatted}.txt`;
}

export default function App() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Modal state
  const [selectedPoint, setSelectedPoint] = useState(null);
  const [logContent, setLogContent] = useState('');
  const [logLoading, setLogLoading] = useState(false);

  useEffect(() => {
    // Fetch the uptime.csv using the Vite /@fs/ prefix
    const fetchCSV = async () => {
      try {
        const response = await fetch('/@fs/home/trogers/Developer/Modem_Diags/output/uptime.csv');
        if (!response.ok) {
          throw new Error('Failed to fetch uptime.csv');
        }
        const csvText = await response.text();
        
        Papa.parse(csvText, {
          header: true,
          skipEmptyLines: true,
          complete: (results) => {
            // Transform data for chart
            const chartData = results.data.map(row => {
              const statusNum = parseInt(row.Status, 10);
              return {
                timestamp: row.Timestamp,
                unixTime: new Date(row.Timestamp).getTime(),
                status: statusNum,
                statusLabel: statusNum === 1 ? 'UP' : 'DOWN',
                filename: getFilename(row.Timestamp, statusNum)
              };
            }).filter(row => !isNaN(row.unixTime)); // Remove any invalid rows
            
            // Sort chronologically
            chartData.sort((a, b) => a.unixTime - b.unixTime);
            setData(chartData);
            setLoading(false);
          },
          error: (err) => {
            setError(err.message);
            setLoading(false);
          }
        });
      } catch (err) {
        setError(err.message);
        setLoading(false);
      }
    };

    fetchCSV();
  }, []);

  const handlePointClick = async (point) => {
    if (!point || !point.payload) return;
    const payload = point.payload;
    setSelectedPoint(payload);
    setLogLoading(true);
    setLogContent('');

    try {
      const response = await fetch(`/@fs/home/trogers/Developer/Modem_Diags/logs/${payload.filename}`);
      if (!response.ok) {
        throw new Error(`Failed to load ${payload.filename}`);
      }
      const text = await response.text();
      setLogContent(text);
    } catch (err) {
      setLogContent(`Error: ${err.message}`);
    } finally {
      setLogLoading(false);
    }
  };

  const handleClose = () => {
    setSelectedPoint(null);
  };

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <Paper sx={{ p: 1.5, backgroundColor: 'rgba(30, 30, 30, 0.9)' }}>
          <Typography variant="body2" color="text.secondary">Time: {data.timestamp}</Typography>
          <Box sx={{ mt: 1, display: 'flex', alignItems: 'center', gap: 1 }}>
            <Typography variant="body2" color="text.secondary">Status:</Typography>
            <Chip 
              size="small" 
              label={data.statusLabel} 
              color={data.status === 1 ? "success" : "error"} 
            />
          </Box>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
            Click to view log
          </Typography>
        </Paper>
      );
    }
    return null;
  };

  return (
    <Box sx={{ flexGrow: 1, height: '100vh', display: 'flex', flexDirection: 'column' }}>
      <AppBar position="static" color="transparent" elevation={0} sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Toolbar>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1, fontWeight: 'bold' }}>
            Modem Status Dashboard
          </Typography>
        </Toolbar>
      </AppBar>

      <Container maxWidth="xl" sx={{ mt: 4, mb: 4, flexGrow: 1, display: 'flex', flexDirection: 'column' }}>
        <Paper 
          sx={{ 
            p: 3, 
            display: 'flex', 
            flexDirection: 'column', 
            flexGrow: 1,
            borderRadius: 2,
            boxShadow: 3
          }}
        >
          <Typography variant="h6" gutterBottom>
            Uptime Timeline
          </Typography>
          
          <Box sx={{ flexGrow: 1, minHeight: 400, position: 'relative' }}>
            {loading && (
              <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
                <CircularProgress />
              </Box>
            )}
            
            {error && (
              <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', color: 'error.main' }}>
                <Typography>Error loading data: {error}</Typography>
              </Box>
            )}
            
            {!loading && !error && data.length === 0 && (
              <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
                <Typography color="text.secondary">No data available in uptime.csv</Typography>
              </Box>
            )}
            
            {!loading && !error && data.length > 0 && (
              <ResponsiveContainer width="100%" height="100%">
                <ScatterChart margin={{ top: 20, right: 30, bottom: 20, left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.2} vertical={false} />
                  <XAxis 
                    dataKey="unixTime" 
                    type="number" 
                    domain={['auto', 'auto']}
                    tickFormatter={(unixTime) => new Date(unixTime).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
                    name="Time" 
                  />
                  <YAxis 
                    dataKey="status" 
                    type="number" 
                    domain={[-0.5, 1.5]} 
                    ticks={[0, 1]}
                    tickFormatter={(val) => val === 1 ? 'UP' : val === 0 ? 'DOWN' : ''}
                    name="Status"
                  />
                  <ZAxis range={[60, 60]} />
                  <Tooltip content={<CustomTooltip />} cursor={{ strokeDasharray: '3 3' }} />
                  <Scatter 
                    name="Modem Status" 
                    data={data} 
                    fill="#90caf9" 
                    onClick={handlePointClick}
                    shape={(props) => {
                      const { cx, cy, payload } = props;
                      const fill = payload.status === 1 ? '#4caf50' : '#f44336';
                      return (
                        <circle cx={cx} cy={cy} r={6} fill={fill} style={{ cursor: 'pointer', transition: 'all 0.2s' }} />
                      );
                    }}
                  />
                </ScatterChart>
              </ResponsiveContainer>
            )}
          </Box>
        </Paper>
      </Container>

      {/* Log Viewer Dialog */}
      <Dialog 
        open={Boolean(selectedPoint)} 
        onClose={handleClose}
        maxWidth="lg"
        fullWidth
        PaperProps={{
          sx: { height: '80vh' }
        }}
      >
        <DialogTitle sx={{ m: 0, p: 2, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Box>
            <Typography variant="h6">Log File: {selectedPoint?.filename}</Typography>
            <Typography variant="body2" color="text.secondary">
              Time: {selectedPoint?.timestamp} | Status: {selectedPoint?.statusLabel}
            </Typography>
          </Box>
          <IconButton
            aria-label="close"
            onClick={handleClose}
            sx={{ color: (theme) => theme.palette.grey[500] }}
          >
            <CloseIcon />
          </IconButton>
        </DialogTitle>
        <DialogContent dividers sx={{ backgroundColor: '#0d0d0d' }}>
          {logLoading ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
              <CircularProgress />
            </Box>
          ) : (
            <pre style={{ 
              margin: 0, 
              whiteSpace: 'pre-wrap', 
              fontFamily: 'monospace',
              fontSize: '0.85rem',
              color: '#e0e0e0'
            }}>
              {logContent}
            </pre>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={handleClose}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
