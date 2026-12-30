import { Navigate, Route, Routes } from 'react-router-dom';
import { PublicLayout, ProtectedRoute, AppLayout } from '../componentes/Layouts.jsx';

import Home from '../pages/landing/Home.jsx';
import Downloads from '../pages/landing/Downloads.jsx';
import About from '../pages/landing/About.jsx';
import Contact from '../pages/landing/Contact.jsx';
import Blogs from '../pages/landing/Blogs.jsx';
import BlogPost from '../pages/landing/BlogsPost.jsx';
import Login from '../pages/auth/Login.jsx';
import Register from '../pages/auth/Register.jsx';
import AdminDashboard from '../pages/admin/Dashboard.jsx';
import AdminOrders from '../pages/admin/orders.jsx';
import AdminLicenses from '../pages/admin/Licenses.jsx';
import AdminUsers from '../pages/admin/users.jsx';
import AdminBlogs from '../pages/admin/Blogs.jsx';
import AdminDownloads from '../pages/admin/Downloads.jsx';
import CustomerDashboard from '../pages/customer/Dashboard.jsx';
import CustomerHistory from '../pages/customer/History.jsx';
import CustomerOrders from '../pages/customer/Orders.jsx';

export default function AppRouter() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/downloads" element={<Downloads />} />
        <Route path="/about" element={<About />} />
        <Route path="/contact" element={<Contact />} />
        <Route path="/blogs" element={<Blogs />} />
        <Route path="/blogs/:slug" element={<BlogPost />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
      </Route>
      <Route element={<ProtectedRoute adminOnly />}>
        <Route element={<AppLayout />}>
          <Route path="/admin" element={<AdminDashboard />} />
          <Route path="/admin/orders" element={<AdminOrders />} />
          <Route path="/admin/licenses" element={<AdminLicenses />} />
          <Route path="/admin/users" element={<AdminUsers />} />
          <Route path="/admin/blogs" element={<AdminBlogs />} />
          <Route path="/admin/downloads" element={<AdminDownloads />} />
        </Route>
      </Route>
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route path="/app" element={<CustomerDashboard />} />
          <Route path="/app/history" element={<CustomerHistory />} />
          <Route path="/app/orders" element={<CustomerOrders />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
