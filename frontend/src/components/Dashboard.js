// frontend/src/components/Dashboard.js
// This is the complete, final version of the main dashboard component for the RegAssure AI platform.
// It integrates all features developed through Phase 1 to Phase 4, serving as the central
// "Compliance Command Center" for the user.

import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import apiClient from '../services/api';
import axios from 'axios';
import { Box, Button, Typography, Paper, TextField, Grid, CircularProgress } from '@mui/material';
import { DataGrid } from '@mui/x-data-grid';

// --- Imports for Phase 4: Charting and Visualization ---
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend, ArcElement } from 'chart.js';
import { Bar, Pie } from 'react-chartjs-2';

// Register the necessary components for Chart.js to function.
ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend, ArcElement);

// --- Phase 4: AnalyticsCharts Component ---
// This component fetches and displays summary analytics for the dashboard.
function AnalyticsCharts() {
    const [chartData, setChartData] = useState(null);

    useEffect(() => {
        const fetchAnalytics = async () => {
            try {
                // Fetch summary data from the dedicated analytics endpoint.
                const response = await apiClient.get('/api/analytics/summary');
                const { alerts_by_type, alerts_by_status } = response.data;

                // Prepare data for the Bar chart (Alerts by Type).
                const barChartData = {
                    labels: Object.keys(alerts_by_type),
                    datasets: [{
                        label: '# of Alerts',
                        data: Object.values(alerts_by_type),
                        backgroundColor: 'rgba(25, 118, 210, 0.5)',
                        borderColor: 'rgba(25, 118, 210, 1)',
                        borderWidth: 1,
                    }],
                };

                // Prepare data for the Pie chart (Alerts by Status).
                const pieChartData = {
                    labels: Object.keys(alerts_by_status),
                    datasets: [{
                        label: 'Alerts by Status',
                        data: Object.values(alerts_by_status),
                        backgroundColor: ['rgba(255, 159, 64, 0.5)', 'rgba(75, 192, 192, 0.5)', 'rgba(255, 99, 132, 0.5)'],
                        borderColor: ['rgba(255, 159, 64, 1)', 'rgba(75, 192, 192, 1)', 'rgba(255, 99, 132, 1)'],
                        borderWidth: 1,
                    }],
                };
                setChartData({ bar: barChartData, pie: pieChartData });
            } catch (error) {
                console.error("Failed to fetch analytics data", error);
            }
        };
        fetchAnalytics();
    }, []);

    // Display a loading message while data is being fetched.
    if (!chartData) return <Typography>Loading analytics...</Typography>;

    return (
        <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>Platform Analytics</Typography>
            <Grid container spacing={4}>
                <Grid item xs={12}>
                    <Typography variant="subtitle1" align="center">Alerts by Type</Typography>
                    <Bar data={chartData.bar} options={{ responsive: true }} />
                </Grid>
                <Grid item xs={12}>
                     <Typography variant="subtitle1" align="center">Alerts by Status</Typography>
                    <Box sx={{maxHeight: '300px', display: 'flex', justifyContent: 'center'}}>
                        <Pie data={chartData.pie} options={{ responsive: true, maintainAspectRatio: false }} />
                    </Box>
                </Grid>
            </Grid>
        </Paper>
    );
}


// --- Phase 3: ComplianceCopilot Component ---
// This component provides the conversational AI chat interface.
function ComplianceCopilot() {
    const [query, setQuery] = useState('');
    const [messages, setMessages] = useState([]);
    const [isLoading, setIsLoading] = useState(false);

    // Handler for submitting a new question to the RAG service.
    const handleQuerySubmit = async (e) => {
        e.preventDefault();
        if (!query.trim()) return;

        const userMessage = { sender: 'user', text: query };
        setMessages(prev => [...prev, userMessage]);
        setIsLoading(true);
        setQuery('');

        try {
            // Call the rag-service on its dedicated port.
            const response = await axios.post('http://localhost:8001/query', { question: query });
            const botMessage = { sender: 'bot', text: response.data.answer };
            setMessages(prev => [...prev, userMessage, botMessage]);
        } catch (error) {
            const errorMessage = { sender: 'bot', text: 'Sorry, I couldn\'t connect to the Copilot service.' };
            setMessages(prev => [...prev, userMessage, errorMessage]);
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <Paper sx={{ p: 2, display: 'flex', flexDirection: 'column', height: '100%' }}>
            <Typography variant="h6" gutterBottom>Compliance Copilot</Typography>
            <Box sx={{ flexGrow: 1, overflowY: 'auto', border: '1px solid #ddd', p: 1, mb: 2, minHeight: '300px' }}>
                {messages.map((msg, index) => (
                    <Box key={index} sx={{ textAlign: msg.sender === 'user' ? 'right' : 'left', mb: 1 }}>
                        <Typography variant="body2" sx={{
                            display: 'inline-block',
                            p: 1,
                            borderRadius: '10px',
                            backgroundColor: msg.sender === 'user' ? '#1976d2' : '#e0e0e0',
                            color: msg.sender === 'user' ? 'white' : 'black'
                        }}>
                            {msg.text}
                        </Typography>
                    </Box>
                ))}
                {isLoading && <CircularProgress size={24} />}
            </Box>
            <Box component="form" onSubmit={handleQuerySubmit} sx={{ display: 'flex' }}>
                <TextField fullWidth size="small" label="Ask a compliance question..." value={query} onChange={(e) => setQuery(e.target.value)} />
                <Button type="submit" variant="contained" sx={{ ml: 1 }}>Send</Button>
            </Box>
        </Paper>
    );
}

// --- Main Dashboard Component ---
// This component brings all the individual pieces together into a cohesive UI.
function Dashboard() {
    const { logout } = useAuth();
    const [alerts, setAlerts] = useState([]);
    const [trade, setTrade] = useState({ symbol: '', quantity: '', price: '' });
    const [error, setError] = useState('');

    // useCallback hook to memoize the fetchAlerts function.
    const fetchAlerts = useCallback(async () => {
        try {
            const response = await apiClient.get('/api/alerts');
            setAlerts(response.data);
        } catch (err) {
            console.error("Failed to fetch alerts", err);
        }
    }, []);

    // useEffect hook to fetch alerts on component mount and then poll every 5 seconds.
    useEffect(() => {
        fetchAlerts();
        const interval = setInterval(fetchAlerts, 5000);
        return () => clearInterval(interval); // Cleanup function to clear the interval
    }, [fetchAlerts]);

    // Handler for submitting a new trade from the form.
    const handleTradeSubmit = async (e) => {
        e.preventDefault();
        setError('');
        try {
            await apiClient.post('/api/trades', {
                symbol: trade.symbol.toUpperCase(),
                quantity: parseInt(trade.quantity),
                price: parseFloat(trade.price)
            });
            // Reset form and refetch alerts
            setTrade({ symbol: '', quantity: '', price: '' });
        } catch (err) {
            setError(err.response?.data?.detail || 'Failed to submit trade.');
        }
    };

    // Column definitions for the MUI DataGrid in the Alert Triage Center.
    const alertColumns = [
        { field: 'id', headerName: 'ID', width: 90 },
        { field: 'alert_type', headerName: 'Alert Type', width: 250 },
        { field: 'details', headerName: 'Details', flex: 1, minWidth: 300 },
        { field: 'status', headerName: 'Status', width: 120 },
        {
            field: 'timestamp',
            headerName: 'Timestamp',
            width: 200,
            valueGetter: (params) => new Date(params.row.timestamp).toLocaleString()
        }
    ];

    return (
        <Box sx={{ mt: 4 }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 4 }}>
                <Typography variant="h4">Compliance Command Center</Typography>
                <Button variant="outlined" onClick={logout}>Logout</Button>
            </Box>

            <Grid container spacing={4}>
                {/* Left column containing analytics and the alert grid */}
                <Grid item xs={12} lg={8}>
                    <Grid container spacing={4} direction="column">
                        <Grid item>
                            <AnalyticsCharts />
                        </Grid>
                        <Grid item>
                            <Paper style={{ height: 600, width: '100%' }}>
                                <Typography variant="h6" sx={{ p: 2 }}>Alert Triage Center</Typography>
                                <DataGrid
                                    rows={alerts}
                                    columns={alertColumns}
                                    pageSize={10}
                                    rowsPerPageOptions={[10]}
                                    />
                            </Paper>
                        </Grid>
                    </Grid>
                </Grid>

                {/* Right column containing the trade submission form and the copilot */}
                <Grid item xs={12} lg={4}>
                    <Grid container spacing={4} direction="column">
                        <Grid item>
                            <Paper sx={{ p: 2 }}>
                                <Typography variant="h6" gutterBottom>Submit a Trade</Typography>
                                <Box component="form" onSubmit={handleTradeSubmit}>
                                    <TextField margin="normal" fullWidth label="Symbol (e.g., RELIANCE)" value={trade.symbol} onChange={(e) => setTrade({ ...trade, symbol: e.target.value })} required />
                                    <TextField margin="normal" fullWidth label="Quantity" type="number" value={trade.quantity} onChange={(e) => setTrade({ ...trade, quantity: e.target.value })} required />
                                    <TextField margin="normal" fullWidth label="Price" type="number" value={trade.price} onChange={(e) => setTrade({ ...trade, price: e.target.value })} required />
                                    {error && <Typography color="error" variant="body2">{error}</Typography>}
                                    <Button type="submit" variant="contained" sx={{ mt: 2 }}>Submit</Button>
                                </Box>
                            </Paper>
                        </Grid>
                        <Grid item>
                            <ComplianceCopilot />
                        </Grid>
                    </Grid>
                </Grid>
            </Grid>
        </Box>
    );
}

export default Dashboard;