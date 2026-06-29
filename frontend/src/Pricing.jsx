
import { Link } from 'react-router-dom';

function Pricing() {
  const packages = [
    { title: "6 Laps – Single", sub: "1 Session", price: "₹499", note: "per session" },
    { title: "6 Laps – Pack of 5", sub: "5 Sessions · 6 Laps each", price: "₹416", note: "per session · get 1 session free" },
    { title: "8 Laps – Single", sub: "1 Session", price: "₹549", note: "per session" },
    { title: "4 Practice + 1 Race", sub: "Championship · 10 Laps", price: "₹649", note: "per pax" }
  ];

  return (
    <div className="pricing-page">
      <div className="page-header">
        <h1>Pricing <span>& Offers</span></h1>
        <p>Official go-karting price and offer board</p>
      </div>

      <section className="section">
        <h2 className="section-title"><span>Racing</span> Packages</h2>
        <div className="pricing-grid">
          {packages.map((pkg, idx) => (
            <div className="pricing-card reveal revealed" key={idx}>
              <h3>{pkg.title}</h3>
              <p className="sub">{pkg.sub}</p>
              <p className="price">{pkg.price}</p>
              <p className="price-note">{pkg.note}</p>
              <Link to="/book" className="btn btn-primary">Book Now</Link>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

export default Pricing;