
import { Link } from 'react-router-dom';
import trackMain from '../assets/images/track-main.jpg';


function Home() {
  return (
    <div className="home-page">
      {/* Hero Block */}
      <header className="hero">
        <div className="hero-bg hero-bg-custom" style={{ backgroundImage: `url(${trackMain})` }}></div>
        <div className="hero-lines"></div>
        <div className="hero-content">
          <h1 className="hero-title reveal revealed">BIG BANG <span className="accent">SPEEDWAY</span></h1>
          <p className="hero-tagline reveal revealed">Go Karting in Dehradun (DDUN)</p>
          <p className="hero-sub reveal revealed">Fast laps, premium karts, race-day energy, and family fun zone - all at one destination.</p>
          <div className="hero-cta reveal revealed">
            <Link to="/book" className="btn btn-primary">Book Your Slot</Link>
            <Link to="/pricing" className="btn btn-outline">See All Packages</Link>
            <a href="https://api.whatsapp.com/send?phone=919837001095&text=Hi%20Big%20Bang%20Speedway" target="_blank" rel="noopener noreferrer" className="btn btn-outline">WhatsApp Booking</a>
          </div>
        </div>
      </header>

      {/* AI Engine Target Identification & Lap Counter Showcase */}
      <section className="section implementation-showcase">
        <h2 className="section-title reveal revealed"><span>AI-Powered</span> Lap Tracking & Detection</h2>
        <div className="media-grid" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
          <div className="glass-card reveal revealed">
            <h3>Smart Race Analysis Engine</h3>
            <p>
              Humari system backend par custom computer vision core pipeline use karti hai. Humne **YOLOv8** object tracking model aur **OpenCV** optimization frames ka use karke real-time identification algorithms build kiye hain.
            </p>
            <p style={{ marginTop: '1rem' }}>
              Yeh live camera feeds se go-karts ki position aur bound-boxes predict karta hai aur accurate lap counter management automatically compute karta hai.
            </p>
            <p className="field-note" style={{ marginTop: '1.5rem', display: 'block' }}>
              *Note: Python scripts (<code>detection.py</code> & <code>lap_counter.py</code>) active integration testing repository layout ke liye <code>/ai-engine</code> block mein protected hain.
            </p>
          </div>
          <div className="media-block reveal revealed">
            <video controls muted loop playsInline style={{ width: '100%', height: '100%', objectFit: 'cover' }}>
              <source src="/videos/Final.mp4" type="video/mp4" />
              Your browser does not support the video tag.
            </video>
          </div>
        </div>
      </section>

      {/* Features Showcase */}
      <section className="section">
        <h2 className="section-title reveal revealed"><span>Why</span> Big Bang Speedway</h2>
        <div className="about-grid">
          <div className="about-card glass-card reveal revealed">
            <h3>Real Track Experience</h3>
            <p>Smooth corners, clean layout, and trained marshals make every session exciting and controlled.</p>
          </div>
          <div className="about-card glass-card reveal revealed">
            <h3>Kids Zone On-Site</h3>
            <p>Extra fun with trampoline, bumper cars, basket ball, and arcade game sessions.</p>
          </div>
        </div>
      </section>

      {/* Track Rules Container */}
      <section className="section">
        <h2 className="section-title reveal revealed"><span>Track</span> Rules</h2>
        <div className="about-card glass-card reveal revealed">
          <ol className="rules-list">
            <li>The accelerator pedal is on the right foot and the brake pedal is on the left foot. Do not push both pedals at the same time.</li>
            <li>Understand the rules, attend briefing, and follow marshals before entering go-karts.</li>
            <li>Do not drive with loose clothing as it may be dangerous during karting.</li>
          </ol>
        </div>
      </section>
    </div>
  );
}

export default Home;