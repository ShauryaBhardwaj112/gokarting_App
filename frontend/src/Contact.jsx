import  { useState } from 'react';
import axios from 'axios';

function Contact() {
  const [formData, setFormData] = useState({ name: '', email: '', phone: '', message: '' });
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const response = await axios.post('http://localhost:5000/api/contact', formData);
      if (response.data.success) {
        alert(response.data.message || 'Thank you! Message received.');
        setFormData({ name: '', email: '', phone: '', message: '' });
      }
    } catch (error) {
  // Isse variable use ho jayega aur ESLint red line turant gayab kar dega
  console.error('API Integration Error:', error);
  alert('Could not reach the server. Please ensure the backend configuration status is running.');
} finally {
      setLoading(false);
    }
  };

  return (
    <div className="contact-page">
      <div className="page-header">
        <h1>Contact <span>Us</span></h1>
        <p>Get in touch – we'd love to hear from you</p>
      </div>

      <section className="section">
        <div className="contact-grid">
          <form className="glass-card reveal revealed" onSubmit={handleSubmit}>
            <h3 className="section-title" style={{ marginBottom: '1.5rem' }}><span>Send</span> a Message</h3>
            <div className="form-group">
              <label>Name</label>
              <input 
                type="text" 
                value={formData.name}
                onChange={(e) => setFormData({...formData, name: e.target.value})}
                placeholder="Your name" required 
              />
            </div>
            <div className="form-group">
              <label>Email</label>
              <input 
                type="email" 
                value={formData.email}
                onChange={(e) => setFormData({...formData, email: e.target.value})}
                placeholder="your@email.com" required 
              />
            </div>
            <div className="form-group">
              <label>Phone</label>
              <input 
                type="tel" 
                value={formData.phone}
                onChange={(e) => setFormData({...formData, phone: e.target.value})}
                placeholder="+91 98370 01095" 
              />
            </div>
            <div className="form-group">
              <label>Message</label>
              <textarea 
                value={formData.message}
                onChange={(e) => setFormData({...formData, message: e.target.value})}
                placeholder="Your message..." required
              ></textarea>
            </div>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Sending...' : 'Send Message'}
            </button>
          </form>

          <div className="contact-info reveal revealed">
            <h3>Contact Details</h3>
            <p><strong>Phone:</strong> <a href="tel:+919837001095">+91 98370 01095</a></p>
            <p><strong>Email:</strong> <a href="mailto:info@bigbangspeedway.com">info@bigbangspeedway.com</a></p>
          </div>
        </div>
      </section>
    </div>
  );
}

export default Contact;