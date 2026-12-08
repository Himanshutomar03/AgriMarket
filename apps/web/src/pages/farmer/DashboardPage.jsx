const stats = [
  { label: 'Active lots', value: '128' },
  { label: 'Avg. mandi price', value: '₹2,480/q' },
  { label: 'Forecast accuracy', value: '92%' },
  { label: 'Pending offers', value: '17' },
];

function FarmerDashboard() {
  return (
    <div>
      <h2>Farmer Dashboard</h2>
      <div className="card-grid">
        {stats.map((item) => (
          <div className="card" key={item.label}>
            <h3>{item.label}</h3>
            <p>{item.value}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

export default FarmerDashboard;
