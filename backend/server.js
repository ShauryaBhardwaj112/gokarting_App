const express = require('express');
const cors = require('cors');
const dotenv = require('dotenv');
const connectDB = require('./config/db');
const contactRoutes = require('./routes/contactRoutes');

// Environment Variables Configuration
dotenv.config();

// Establish Database Connection
connectDB();

const app = express();

// Middlewares
app.use(cors());
app.use(express.json()); // Body-parser for handling JSON payloads

// Root API Routes Endpoint Integration
app.use('/api/contact', contactRoutes);

// Health Check Route
app.get('/', (req, res) => {
  res.send('Big Bang Speedway Management API is running safely...');
});

const PORT = process.env.PORT || 5000;
app.listen(PORT, () => {
  console.log(`Backend Server executed successfully on port: ${PORT}`);
});