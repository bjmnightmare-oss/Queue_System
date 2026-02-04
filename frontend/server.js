const express = require('express');
const axios = require('axios');
const path = require('path');
const fs = require('fs');

const app = express();

// Konfigurasi
const PORT = process.env.PORT || 3000;
const BACKEND_URL = process.env.BACKEND_URL || 'http://backend:5000';

console.log('Starting frontend server...');
console.log('Backend URL:', BACKEND_URL);

// Middleware
app.use(express.json());
app.use(express.urlencoded({ extended: true }));
app.use(express.static('public'));

// Test endpoint
app.get('/test', (req, res) => {
    res.json({
        message: 'Frontend is running!',
        backend_url: BACKEND_URL,
        timestamp: new Date().toISOString()
    });
});

// Health check
app.get('/health', (req, res) => {
    res.json({ status: 'healthy', service: 'frontend' });
});

// Proxy ke backend dengan error handling
const proxyRequest = async (req, res, method, endpoint, data = null) => {
    try {
        console.log(`Proxying ${method} to ${BACKEND_URL}${endpoint}`);
        
        const config = {
            method,
            url: `${BACKEND_URL}${endpoint}`,
            headers: {
                'Content-Type': 'application/json'
            }
        };

        if (data) {
            config.data = data;
        }

        const response = await axios(config);
        res.json(response.data);
    } catch (error) {
        console.error('Proxy error:', error.message);
        
        if (error.response) {
            // Backend merespon dengan error
            res.status(error.response.status).json({
                success: false,
                message: error.response.data.message || 'Backend error',
                error: error.message
            });
        } else if (error.request) {
            // Tidak ada response dari backend
            res.status(503).json({
                success: false,
                message: 'Backend service unavailable',
                error: error.message
            });
        } else {
            // Error lainnya
            res.status(500).json({
                success: false,
                message: 'Internal server error',
                error: error.message
            });
        }
    }
};

// API Routes - Proxy ke backend
app.post('/api/antrian', (req, res) => {
    proxyRequest(req, res, 'POST', '/api/antrian', req.body);
});

app.get('/api/antrian', (req, res) => {
    proxyRequest(req, res, 'GET', '/api/antrian');
});

app.put('/api/antrian/panggil/:nomor', (req, res) => {
    proxyRequest(req, res, 'PUT', `/api/antrian/panggil/${req.params.nomor}`);
});

app.put('/api/antrian/selesai/:nomor', (req, res) => {
    proxyRequest(req, res, 'PUT', `/api/antrian/selesai/${req.params.nomor}`);
});

app.delete('/api/antrian/reset', (req, res) => {
    proxyRequest(req, res, 'DELETE', '/api/antrian/reset');
});

// Serve HTML
app.get('/', (req, res) => {
    // Buat file HTML sederhana jika tidak ada
    const htmlContent = `
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Sistem Antrian</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 0;
                padding: 20px;
                background: #f0f2f5;
            }
            .container {
                max-width: 800px;
                margin: 0 auto;
                background: white;
                padding: 30px;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            h1 {
                color: #333;
                text-align: center;
            }
            .status {
                padding: 10px;
                margin: 10px 0;
                border-radius: 5px;
                text-align: center;
            }
            .success {
                background: #d4edda;
                color: #155724;
            }
            .error {
                background: #f8d7da;
                color: #721c24;
            }
            button {
                padding: 10px 20px;
                margin: 5px;
                border: none;
                border-radius: 5px;
                cursor: pointer;
                font-size: 16px;
            }
            .btn-primary {
                background: #007bff;
                color: white;
            }
            .btn-secondary {
                background: #6c757d;
                color: white;
            }
            .antrian-item {
                padding: 15px;
                border: 1px solid #ddd;
                margin: 10px 0;
                border-radius: 5px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🚀 Sistem Antrian</h1>
            
            <div id="status" class="status"></div>
            
            <div>
                <h3>Ambil Antrian</h3>
                <input type="text" id="nama" placeholder="Nama pelanggan" style="padding: 10px; width: 200px;">
                <select id="layanan" style="padding: 10px; margin-left: 10px;">
                    <option value="Umum">Umum</option>
                    <option value="Prioritas">Prioritas</option>
                    <option value="Khusus">Khusus</option>
                </select>
                <button class="btn-primary" onclick="ambilAntrian()">Ambil Antrian</button>
            </div>
            
            <div style="margin-top: 30px;">
                <h3>Daftar Antrian</h3>
                <button class="btn-secondary" onclick="loadAntrian()">Refresh</button>
                <button class="btn-secondary" onclick="resetAntrian()">Reset Semua</button>
                <div id="antrianList" style="margin-top: 20px;"></div>
            </div>
            
            <div style="margin-top: 30px;">
                <h3>Debug Info</h3>
                <div id="debugInfo"></div>
            </div>
        </div>

        <script>
            async function showStatus(message, type) {
                const statusDiv = document.getElementById('status');
                statusDiv.textContent = message;
                statusDiv.className = 'status ' + type;
                setTimeout(() => {
                    statusDiv.textContent = '';
                    statusDiv.className = 'status';
                }, 3000);
            }

            async function ambilAntrian() {
                const nama = document.getElementById('nama').value;
                const layanan = document.getElementById('layanan').value;
                
                if (!nama) {
                    showStatus('Nama harus diisi!', 'error');
                    return;
                }
                
                try {
                    const response = await fetch('/api/antrian', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json'
                        },
                        body: JSON.stringify({ nama, layanan })
                    });
                    
                    const result = await response.json();
                    
                    if (result.success) {
                        showStatus('Antrian berhasil diambil! Nomor: ' + result.data.nomor, 'success');
                        document.getElementById('nama').value = '';
                        loadAntrian();
                    } else {
                        showStatus('Error: ' + result.message, 'error');
                    }
                } catch (error) {
                    showStatus('Error: ' + error.message, 'error');
                }
            }

            async function loadAntrian() {
                try {
                    const response = await fetch('/api/antrian');
                    const result = await response.json();
                    
                    if (result.success) {
                        displayAntrian(result.data);
                    } else {
                        showStatus('Error: ' + result.message, 'error');
                    }
                } catch (error) {
                    showStatus('Error: ' + error.message, 'error');
                }
            }

            function displayAntrian(antrianList) {
                const container = document.getElementById('antrianList');
                
                if (!antrianList || antrianList.length === 0) {
                    container.innerHTML = '<p>Tidak ada antrian</p>';
                    return;
                }
                
                let html = '';
                antrianList.forEach(antrian => {
                    const statusText = antrian.status.replace('_', ' ');
                    const waktu = new Date(antrian.waktu_daftar).toLocaleTimeString();
                    
                    html += \`
                    <div class="antrian-item">
                        <strong>#\${antrian.nomor}</strong> - \${antrian.nama}<br>
                        Layanan: \${antrian.layanan}<br>
                        Status: \${statusText}<br>
                        Waktu: \${waktu}
                    </div>
                    \`;
                });
                
                container.innerHTML = html;
            }

            async function resetAntrian() {
                if (!confirm('Reset semua antrian?')) return;
                
                try {
                    const response = await fetch('/api/antrian/reset', {
                        method: 'DELETE'
                    });
                    
                    const result = await response.json();
                    
                    if (result.success) {
                        showStatus(result.message, 'success');
                        loadAntrian();
                    } else {
                        showStatus('Error: ' + result.message, 'error');
                    }
                } catch (error) {
                    showStatus('Error: ' + error.message, 'error');
                }
            }

            // Load antrian saat halaman dimuat
            document.addEventListener('DOMContentLoaded', function() {
                loadAntrian();
                
                // Test koneksi
                fetch('/test')
                    .then(res => res.json())
                    .then(data => {
                        document.getElementById('debugInfo').innerHTML = \`
                            <p>Frontend: \${data.message}</p>
                            <p>Backend URL: \${data.backend_url}</p>
                            <p>Time: \${data.timestamp}</p>
                        \`;
                    });
            });
        </script>
    </body>
    </html>
    `;
    
    res.send(htmlContent);
});

// Start server
app.listen(PORT, '0.0.0.0', () => {
    console.log(`Frontend server running on http://0.0.0.0:${PORT}`);
    console.log('Backend URL:', BACKEND_URL);
});