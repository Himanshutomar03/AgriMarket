import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import FarmerDashboard from './pages/farmer/DashboardPage';
import MarketPricesPage from './pages/farmer/MarketPricesPage';
import HistoricalPricesPage from './pages/farmer/HistoricalPricesPage';
import ForecastingPage from './pages/farmer/ForecastingPage';
import MarketComparisonPage from './pages/farmer/MarketComparisonPage';
import BuyerMarketplacePage from './pages/farmer/BuyerMarketplacePage';
import CreateLotPage from './pages/farmer/CreateLotPage';
import QualityReportsPage from './pages/farmer/QualityReportsPage';
import FarmerTransactionsPage from './pages/farmer/TransactionsPage';
import BuyerDashboardPage from './pages/buyer/DashboardPage';
import AvailableLotsPage from './pages/buyer/AvailableLotsPage';
import BuyerDemandPage from './pages/buyer/DemandManagementPage';
import SubmitOffersPage from './pages/buyer/SubmitOffersPage';
import PurchaseHistoryPage from './pages/buyer/PurchaseHistoryPage';
import AdminDashboardPage from './pages/admin/DashboardPage';
import UserManagementPage from './pages/admin/UserManagementPage';
import BuyerVerificationPage from './pages/admin/BuyerVerificationPage';
import MarketDataManagementPage from './pages/admin/MarketDataManagementPage';
import QualityVerificationPage from './pages/admin/QualityVerificationPage';
import GrievanceManagementPage from './pages/admin/GrievanceManagementPage';

const navItems = [
  { label: 'Farmer Dashboard', to: '/farmer' },
  { label: 'Market Prices', to: '/farmer/prices' },
  { label: 'Buyer Dashboard', to: '/buyer' },
  { label: 'Admin Dashboard', to: '/admin' },
];

function App() {
  return (
    <BrowserRouter>
      <div className="app-shell">
        <header className="topbar">
          <h1>AgriMarket Intelligence</h1>
          <nav>
            {navItems.map((item) => (
              <NavLink key={item.to} to={item.to} end>
                {item.label}
              </NavLink>
            ))}
          </nav>
        </header>

        <main className="page-content">
          <Routes>
            <Route path="/" element={<FarmerDashboard />} />
            <Route path="/farmer" element={<FarmerDashboard />} />
            <Route path="/farmer/prices" element={<MarketPricesPage />} />
            <Route path="/farmer/historical" element={<HistoricalPricesPage />} />
            <Route path="/farmer/forecast" element={<ForecastingPage />} />
            <Route path="/farmer/compare" element={<MarketComparisonPage />} />
            <Route path="/farmer/marketplace" element={<BuyerMarketplacePage />} />
            <Route path="/farmer/lots/create" element={<CreateLotPage />} />
            <Route path="/farmer/quality" element={<QualityReportsPage />} />
            <Route path="/farmer/transactions" element={<FarmerTransactionsPage />} />

            <Route path="/buyer" element={<BuyerDashboardPage />} />
            <Route path="/buyer/lots" element={<AvailableLotsPage />} />
            <Route path="/buyer/demand" element={<BuyerDemandPage />} />
            <Route path="/buyer/offers" element={<SubmitOffersPage />} />
            <Route path="/buyer/history" element={<PurchaseHistoryPage />} />

            <Route path="/admin" element={<AdminDashboardPage />} />
            <Route path="/admin/users" element={<UserManagementPage />} />
            <Route path="/admin/buyers" element={<BuyerVerificationPage />} />
            <Route path="/admin/markets" element={<MarketDataManagementPage />} />
            <Route path="/admin/quality" element={<QualityVerificationPage />} />
            <Route path="/admin/grievances" element={<GrievanceManagementPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
