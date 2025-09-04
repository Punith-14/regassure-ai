import React from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import { CssBaseline, Container } from '@mui/material';

function App() {
    return (
        <AuthProvider>
            <CssBaseline />
            <Container>
                <AppContent />
            </Container>
        </AuthProvider>
    );
}

function AppContent() {
    const { token } = useAuth();
    return token ? <Dashboard /> : <Login />;
}

export default App;