// =========================
// 1. Firebase Configuration
// =========================
const firebaseConfig = {
  apiKey: "AIzaSyByoKKw635H0_F3dzimF99kQG6q-Wddb4Y",
  authDomain: "mymap-cb225.firebaseapp.com",
  projectId: "mymap-cb225",
  storageBucket: "mymap-cb225.firebasestorage.app",
  messagingSenderId: "728321152094",
  appId: "1:728321152094:web:7f01424794e57898b110cf"
};

// Initialize Firebase
firebase.initializeApp(firebaseConfig);

// Firestore
const db = firebase.firestore();


// =========================
// 2. Initialize the Map
// =========================
const map = L.map('map').setView([12.9141, 74.8560], 13);

// Base Map
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  attribution: '© OpenStreetMap contributors'
}).addTo(map);


// =========================
// 3. REMOVE Static Sites (Already commented out by you)
// Make sure NOT to run sites.forEach because sites[] is deleted.
// =========================

// ❌ REMOVE THIS BLOCK — it caused errors because `sites` is undefined
/*
sites.forEach(site => {
  const marker = L.marker(site.coords).addTo(map);

  let popupContent = `
    <div style="max-width:320px; font-family: Arial;">
      <img src="${site.images[0]}" alt="${site.name}"
           style="width:100%; max-width:320px; height:150px; object-fit:cover; border-radius:8px 8px 0 0; margin-bottom:8px;">
      <h3 style="margin:0 0 7px 0; color:#1a73e8; font-size:18px;">${site.name}</h3>
      <p style="margin:0;"><b>Type:</b> ${site.type}</p>
      <p style="margin:0;"><b>Details:</b> ${site.details}</p>
      <p style="margin:0;"><b>Timings:</b> ${site.timings}</p>
      <p style="margin:0;"><b>Festival:</b> ${site.festival}</p>
    </div>
  `;

  marker.bindPopup(popupContent, { maxWidth: 330 });

  marker.on('click', function () {
    map.setView(site.coords, 17, { animate: true });
  });
});
*/


// =========================
// 4. Load markers from Firestore
// =========================

function loadFirebaseMarker() {
  db.collection("marker").get().then(snapshot => {
    snapshot.forEach(doc => {
      const data = doc.data();
      const id = doc.id;

      // Full popup layout
      let popupHTML = `
        <div style="max-width:320px; font-family: Arial;">
          <img src="${data.image[0]}" 
               style="width:100%; height:150px; object-fit:cover; border-radius:8px 8px 0 0; margin-bottom:8px;">
          
          <h3 style="margin:0 0 7px 0; color:#1a73e8; font-size:18px;">
            ${data.name}
          </h3>

          <p style="margin:0;"><b>Type:</b> ${data.type}</p>
          <p style="margin:0;"><b>Details:</b> ${data.details}</p>
          <p style="margin:0;"><b>Timings:</b> ${data.time}</p>
          <p style="margin:0;"><b>Festival:</b> ${data.festival}</p>
        </div>
      `;

      // Add marker
      L.marker([data.lat, data.lng])
        .addTo(map)
        .bindPopup(popupHTML);
    });
  });
}

loadFirebaseMarker();


// =========================
// 5. REMOVE click-to-add markers (as you requested earlier)
// =========================

// ❌ This block caused unwanted prompts – now disabled
/*
map.on("click", async function (e) {
  let name = prompt("Enter place name:");
  if (!name) return;

  let description = prompt("Enter description:");
  if (!description) return;

  const lat = e.latlng.lat;
  const lng = e.latlng.lng;

  db.collection("markers").add({
    name,
    description,
    lat,
    lng
  })
  .then(() => {
    alert("Marker saved!");
    L.marker([lat, lng])
      .addTo(map)
      .bindPopup(`<b>${name}</b><br>${description}`);
  });
});
*/
