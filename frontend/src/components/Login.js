import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import apiClient from '../services/api';
import { Box, Button, TextField, Typography, Alert, Tabs, Tab } from '@mui/material';
import axios from 'axios';

function Login() {
    const { login } = useAuth();
    const [isLogin, setIsLogin] = useState(true);
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [tenantName, setTenantName] = useState('');
    const [error, setError] = useState('');

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        try {
            if (isLogin) {
                const formData = new URLSearchParams();
                formData.append('username', username);
                formData.append('password', password);
                const response = await axios.post('http://localhost:8000/token', formData);
                login(response.data.access_token);
            } else {
                await apiClient.post('/register', { tenant_name: tenantName, username, password });
                alert('Registration successful! Please log in.');
                setIsLogin(true);
            }
        } catch (err) {
            setError(err.response?.data?.detail || 'An error occurred.');
        }
    };

    return (
        <Box sx={{ mt: 8, display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
            <Typography component="h1" variant="h5">RegAssure AI</Typography>
            <Tabs value={isLogin} onChange={() => setIsLogin(!isLogin)} sx={{ mb: 2 }}>
                <Tab label="Login" value={true} />
                <Tab label="Register" value={false} />
            </Tabs>
            <Box component="form" onSubmit={handleSubmit} sx={{ mt: 1 }}>
                {!isLogin && (
                    <TextField margin="normal" required fullWidth label="Broker Name (Tenant)" value={tenantName} onChange={(e) => setTenantName(e.target.value)} />
                )}
                <TextField margin="normal" required fullWidth label="Username" value={username} onChange={(e) => setUsername(e.target.value)} />
                <TextField margin="normal" required fullWidth label="Password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
                {error && <Alert severity="error" sx={{ width: '100%', mt: 2 }}>{error}</Alert>}
                <Button type="submit" fullWidth variant="contained" sx={{ mt: 3, mb: 2 }}>
                    {isLogin ? 'Sign In' : 'Register'}
                </Button>
            </Box>
        </Box>
    );
}

export default Login;