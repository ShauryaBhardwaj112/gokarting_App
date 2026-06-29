
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';

// Layout Components
import Navbar from './components/Navbar.jsx';
import Footer from './components/Footer.jsx';
import FloatingCTA from './components/FloatingCTA.jsx';

// Core Pages (Lowercased Paths to Match Your System)
import Home from './pages/home.jsx'; 
import Pricing from './pages/Pricing.jsx';
import Contact from './pages/Contact.jsx';

// Stylesheet
import './assets/css/style.css'; 

// Temporary Placeholders for other links
const About = () => <div style={{padding: '8rem 2rem', textAlign: 'center'}}><h2>About Section</h2></div>;
const Gallery = () => <div style={{padding: '8rem 2rem', textAlign: 'center'}}><h2>Gallery Section</h2></div>;
const Location = () => <div style={{padding: '8rem 2rem', textAlign: 'center'}}><h2>Location Section</h2></div>;
const Booking = () => <div style={{padding: '8rem 2rem', textAlign: 'center'}}><h2>Booking Section</h2></div>;

function App() {
  return (
    <Router>
      <Navbar />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/about" element={<About />} />
        <Route path="/pricing" element={<Pricing />} />
        <Route path="/gallery" element={<Gallery />} />
        <Route path="/location" element={<Location />} />
        <Route path="/contact" element={<Contact />} />
        <Route path="/book" element={<Booking />} />
      </Routes>
      <FloatingCTA />
      <Footer />
    </Router>
  );
}

export default App;