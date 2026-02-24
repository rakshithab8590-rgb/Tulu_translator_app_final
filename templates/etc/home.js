import React from "react";

export default function App() {
  return (
    <div style={{ 
      fontFamily: "Segoe UI, Arial, sans-serif",
      minHeight: "100vh",
      background: "linear-gradient(to bottom right, #f9fcff 60%, #dcedfa 100%)"
    }}>
      <nav style={{
        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        padding: '24px 32px 16px 32px', background: 'white', boxShadow: '0 1px 6px #0001'
      }}>
        <div style={{ fontWeight: 700, fontSize: 28 }}>
          <span style={{ color: "#41bdd3" }}>Tulu</span>
          <span style={{ color: "#e08341" }}> Guide</span>
        </div>
        <div style={{ display: 'flex', gap: 30, alignItems: 'center', fontSize: 16 }}>
          <a style={navLink} href="#">Home</a>
          <a style={navLink} href="#">Translator</a>
          <a style={navLink} href="#">Tourist Guide</a>
          <a style={navLink} href="#">Restaurants</a>
          <a style={navLink} href="#" title="Login">&#x1f511; Login</a>
        </div>
      </nav>
      <main style={{ maxWidth: 1280, margin: "0 auto", display: "flex", alignItems: "center", padding: "50px 0 0 0" }}>
        <section style={{ flex: 1, minWidth: 350 }}>
          <h1 style={{
            fontSize: 54, margin: 0,
            fontWeight: 700, letterSpacing: "-2px"
          }}>
            <span style={{ color: "#222" }}>Discover </span>
            <span style={{ color: "#1bb4e7" }}>Tulu </span>
            <span style={{ color: "#e08341" }}>Nadu</span>
          </h1>
          <p style={{ fontSize: 20, maxWidth: 440, color: "#3c4d5f", margin: "24px 0" }}>
            Your complete guide to Tulu language, culture, and tourism. Translate, explore, and experience the coastal heritage of Karnataka.
          </p>
          <div style={{ marginTop: 26, display: "flex", gap: 16 }}>
            <button style={{
              background: "#29b7db", color: "white", fontWeight: 600, border: "none", padding: "13px 32px",
              fontSize: 18, borderRadius: 8, boxShadow: "0 2px 8px #0001", cursor: "pointer"
            }}>
              Get Started &rarr;
            </button>
            <button style={{
              background: "white", color: "#26a0c9", fontWeight: 600, padding: "13px 28px",
              fontSize: 17, borderRadius: 8, border: "1.3px solid #bfe5fc", cursor: "pointer"
            }}>
              Explore Guide
            </button>
          </div>
        </section>
        <div style={{ flex: "0 1 410px", marginLeft: 24 }}>
          <img
            src="https://img.freepik.com/free-photo/beautiful-tropical-beach-sea-ocean-with-umbrella-chair-around-swimming-pool-hotel-resort_74190-1016.jpg"
            alt="Tulu Nadu beach"
            style={{
              width: 410, height: 260, borderRadius: 20, objectFit: "cover",
              boxShadow: "0 7px 32px #0002"
            }}
          />
        </div>
      </main>
    </div>
  );
}

const navLink = {
  color: "#3a7cb2",
  textDecoration: "none",
  fontWeight: 500,
  padding: "5px 10px",
  borderRadius: 5,
  transition: "background 0.2s",
  cursor: "pointer"
};
