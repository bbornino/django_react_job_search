import React, { useState, useEffect } from 'react';
import { useAuthUser, useIsAuthenticated, useSignOut } from 'react-auth-kit';
import { Route, Routes, Link, useNavigate, useLocation } from 'react-router-dom';
import { initGA, logPageView } from './utils/analytics';
import {
  Collapse, Navbar, NavbarBrand, NavbarToggler, Nav, NavItem, NavLink,
  UncontrolledDropdown, DropdownToggle, DropdownMenu, DropdownItem
} from "reactstrap";
import "bootstrap/dist/css/bootstrap.min.css";
import "./App.css";
import { useApiRequest } from "./utils/useApiRequest";

import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import {
  faUser,
  faSignal,
  faBriefcase,
  faClipboardList,
  faLocationDot,
  faDiagramProject,
  faRightFromBracket,
  faSliders,
  faTableList,
} from '@fortawesome/free-solid-svg-icons';

// Static Components / Pages
import Welcome from "./components/static/Welcome";
import About from "./components/static/About";
import BooleanSearch from "./components/static/BooleanSearch";
import FinancialAssistance from "./components/static/FinancialAssistance";
import JobHuntTips from "./components/static/JobHuntTips";
import JobHuntCompanies from './components/static/JobHuntCompanies';
import ReleaseHistory from "./components/static/ReleaseHistory";
import Secret from "./components/static/Secret";

// User Components / Pages
import Login from "./components/user/Login";
import Register from './components/user/Register';
import UserManagement from './components/user/UserManagement';
import UserProfileEdit from './components/user/UserProfileEdit';


import ProtectedRoute from "./components/shared/ProtectedRoute";
import Dashboard from "./components/Dashboard";
import JobSiteList from "./components/JobSiteList";
import JobSiteView from "./components/JobSiteView";
import JobSiteEdit from "./components/JobSiteEdit";
import JobPostingList from "./components/JobPostingList";
import JobPostingEdit from "./components/JobPostingEdit";
import OpportunityList from "./components/OpportunityList";
import OpportunityDetails from "./components/OpportunityDetails";
import Reports from "./components/Reports";

import DropdownOptionsEdit from "./components/config/DropdownOptionsEdit";
import DashboardReportConfigEdit from "./components/config/DashboardReportConfigEdit";

console.log(process.env.NODE_ENV);  // Should log "development"


function App() {
  const isAuthenticated = useIsAuthenticated(); // Hook to check if user is authenticated
  const user = useAuthUser(); // Hook to get the user object
  const signOut = useSignOut();  // Hook to handle sign out
  const [isOpen, setIsOpen] = useState(false);
  // useSetupAxiosInterceptor(); // This will set up the Axios interceptor
  const { apiRequest } = useApiRequest();
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    // Initialize GA once and log page view for route changes
    initGA();  // Run once on mount

    const handleRouteChange = () => {
      logPageView();  // Track page views on route change
    };

    // Subscribe to route changes (no need for location.listen in react-router-dom v6)
    handleRouteChange(); // Log the page view when the app first loads

  }, [location]);  // Add 'location' to the dependency array

  // Toggle the navigation bar
  const toggle = () => setIsOpen((prevState) => !prevState);

  const handleLogout = async () => {
    // Make the logout API call to invalidate the token
    await apiRequest('/api/logout/', {}, { method: 'POST' }); // Adjust the endpoint if needed
    signOut();  // Sign out the user
    localStorage.removeItem("access_token");

    navigate("/");// Redirect to home page after logout
  };

  // Note: <BrowserRouter> is defined in index.js!
  return (
    <div>
      <Navbar color="light" light expand="md">
        <NavbarBrand href="/">Job Search Tracker</NavbarBrand>
        <NavbarToggler onClick={toggle} />
        <Collapse isOpen={isOpen} navbar>

          {isAuthenticated() ? (
            <Nav className="ml-auto" navbar>
              <NavItem>
                <NavLink href="/dashboard">Dashboard</NavLink>
              </NavItem>
              {/* Static Pages Submenu */}
              <UncontrolledDropdown nav inNavbar>
                <DropdownToggle nav caret>
                  Information
                </DropdownToggle>
                <DropdownMenu end>
                  <DropdownItem tag={Link} to="/about">About</DropdownItem>
                  <DropdownItem tag={Link} to="/job-hunt-tips">Job Hunt Tips</DropdownItem>
                  <DropdownItem tag={Link} to="/job-hunt-companies">Job Hunt Companies</DropdownItem>
                  <DropdownItem tag={Link} to="/boolean-search">Boolean Search</DropdownItem>
                  <DropdownItem tag={Link} to="/financial-assistance">Financial Assistance Programs</DropdownItem>
                  <DropdownItem divider />
                  <DropdownItem tag={Link} to="/release-history">Release History</DropdownItem>
                </DropdownMenu>
              </UncontrolledDropdown>
              <NavItem>
                <NavLink href="/job-sites">Job Sites</NavLink>
              </NavItem>
              <NavItem>
                <NavLink href="/job-postings">Job Postings</NavLink>
              </NavItem>
              <NavItem>
                <NavLink href="/opportunities">Opportunities</NavLink>
              </NavItem>

              {/* Reports Submenu */}
              <UncontrolledDropdown nav inNavbar>
                <DropdownToggle nav caret>
                  Reports
                </DropdownToggle>
                <DropdownMenu end>
                  <DropdownItem tag={Link} to="/reports/postingsAppliedSince">Postings Applied</DropdownItem>
                  <DropdownItem tag={Link} to="/reports/perSite">Per Site</DropdownItem>
                  <DropdownItem tag={Link} to="/reports/perWeek">Per Week</DropdownItem>
                  <DropdownItem tag={Link} to="/reports/emptyPostingUrlDomain">Postings with Empty Posting URL Domain</DropdownItem>
                  <DropdownItem tag={Link} to="/reports/postingUrlDomain">Postings with Posting URL Domain</DropdownItem>
                  <DropdownItem tag={Link} to="/reports/perJobBoard">Postings Per Posting URL Domain</DropdownItem>
                </DropdownMenu>
              </UncontrolledDropdown>
            </Nav>
          ) : (
            <Nav className="ml-auto" navbar>
              <NavItem><NavLink href="/">Welcome</NavLink></NavItem>
              <NavItem><NavLink href="/about">About</NavLink></NavItem>
              <NavItem><NavLink href="/job-hunt-tips">Job Hunt Tips</NavLink></NavItem>
              <NavItem><NavLink href="/job-hunt-companies">Job Hunt Companies</NavLink></NavItem>
              <NavItem><NavLink href="/boolean-search">Boolean Search</NavLink></NavItem>
              <NavItem><NavLink href="/financial-assistance">Financial Assistance Programs</NavLink></NavItem>
              <NavItem><NavLink href="/release-history">Release History</NavLink></NavItem>
            </Nav>
          )}


          <Nav className="ms-auto" navbar>
            {isAuthenticated() ? (
              <UncontrolledDropdown nav inNavbar>
                <DropdownToggle nav caret>
                  Hi {user()?.first_name || 'First Name Not Available'}!
                </DropdownToggle>
                <DropdownMenu end>
                  <DropdownItem tag={Link} to="/edit-profile">
                    <FontAwesomeIcon icon={faUser} className="me-2" />Edit Profile</DropdownItem>
                  <DropdownItem tag={Link} to="/edit-dashboard-report">
                    <FontAwesomeIcon icon={faTableList} className="me-2" />Edit Dashboard Report</DropdownItem>
                  <DropdownItem divider />

                  <DropdownItem header>
                    <FontAwesomeIcon icon={faSliders} className="me-2" />
                    Manage Dropdown Options
                  </DropdownItem>
                  <DropdownItem tag={Link} to="/dropdown-edit/application-source">
                    <FontAwesomeIcon icon={faClipboardList} className="me-2" /> Posting URL Domain </DropdownItem>
                  <DropdownItem tag={Link} to="/dropdown-edit/employment-type">
                    <FontAwesomeIcon icon={faBriefcase} className="me-2" /> Employment Type </DropdownItem>
                  <DropdownItem tag={Link} to="/dropdown-edit/posting-status">
                    <FontAwesomeIcon icon={faSignal} className="me-2" /> Posting Status </DropdownItem>
                  <DropdownItem tag={Link} to="/dropdown-edit/location-type">
                    <FontAwesomeIcon icon={faLocationDot} className="me-2" /> Location Type </DropdownItem>
                  <DropdownItem tag={Link} to="/dropdown-edit/recruitment-stage">
                    <FontAwesomeIcon icon={faDiagramProject} className="me-2" /> Recruitment Stage </DropdownItem>
                  <DropdownItem divider />
                  <DropdownItem onClick={handleLogout}>
                    <FontAwesomeIcon icon={faRightFromBracket} className="me-2" />Logout</DropdownItem>
                </DropdownMenu>
              </UncontrolledDropdown>
            ) : (
              <>
                <NavItem>
                  <NavLink tag={Link} to="/login">Login</NavLink>
                </NavItem>
                <NavItem>
                  <NavLink tag={Link} to="/register">Register</NavLink>
                </NavItem>
              </>
            )}
          </Nav>
        </Collapse>
      </Navbar>

      <Routes>
        {/* Conditional Routing for / based on Authentication */}
        <Route path="/" element={isAuthenticated() ? <Dashboard /> : <Welcome />} />

        {/* Public Routes */}
        <Route path="/welcome" element={<Welcome />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/about" element={<About />} />
        <Route path="/job-hunt-tips" element={<JobHuntTips />} />
        <Route path="/job-hunt-companies" element={<JobHuntCompanies />} />
        <Route path="/release-history" element={<ReleaseHistory />} />
        <Route path="/financial-assistance" element={<FinancialAssistance />} />
        <Route path="/boolean-search" element={<BooleanSearch />} />

        {/* Protected Routes */}
        <Route path="/secret" element={<ProtectedRoute element={<Secret />} />} />
        <Route path="/dashboard" element={<ProtectedRoute element={<Dashboard />} />} />
        <Route path="/job-sites" element={<ProtectedRoute element={<JobSiteList />} />} />
        <Route path="/job-site-view/:id" element={<ProtectedRoute element={<JobSiteView />} />} />
        <Route path="/job-site-new" element={<ProtectedRoute element={<JobSiteEdit />} />} />
        <Route path="/job-site-new/:id" element={<ProtectedRoute element={<JobSiteEdit />} />} />
        <Route path="/job-site-edit" element={<ProtectedRoute element={<JobSiteEdit />} />} />
        <Route path="/job-site-edit/:id" element={<ProtectedRoute element={<JobSiteEdit />} />} />
        <Route path="/job-postings" element={<ProtectedRoute element={<JobPostingList />} />} />
        <Route path="/job-posting-new/" element={<ProtectedRoute element={<JobPostingEdit />} />} />
        <Route path="/job-posting-new/:id" element={<ProtectedRoute element={<JobPostingEdit />} />} />
        <Route path="/job-posting-edit/:id" element={<ProtectedRoute element={<JobPostingEdit />} />} />
        <Route path="/dropdown-edit/:name" element={<ProtectedRoute element={<DropdownOptionsEdit />} />} />
        <Route path="/opportunities" element={<ProtectedRoute element={<OpportunityList />} />} />
        <Route path="/opportunity-details" element={<ProtectedRoute element={<OpportunityDetails />} />} />
        <Route path="/opportunity-details/:id" element={<ProtectedRoute element={<OpportunityDetails />} />} />
        <Route path="/reports" element={<ProtectedRoute element={<Reports />} />} />
        <Route path="/reports/:reportType/:referenceDate?" element={<ProtectedRoute element={<Reports />} />} />
        <Route path="/edit-profile" element={<ProtectedRoute element={<UserProfileEdit />} />} />
        <Route path="/edit-dashboard-report" element={<ProtectedRoute element={<DashboardReportConfigEdit />} />} />
      </Routes>
    </div>
  );
}

export default App;
