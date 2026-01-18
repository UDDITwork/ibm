import { useState, useEffect } from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';
import Header from './Header';
import { tenantApi, setTenantId } from '../../lib/api';
import type { Tenant } from '../../types';

export default function MainLayout() {
  const [tenant, setTenant] = useState<Tenant | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    initializeTenant();
  }, []);

  const initializeTenant = async () => {
    try {
      // Try to get existing tenants
      const tenants = await tenantApi.list();

      if (tenants.length > 0) {
        // Use the first tenant
        setTenant(tenants[0]);
        setTenantId(tenants[0].id);
      } else {
        // Create a demo tenant
        const newTenant = await tenantApi.create({
          name: 'Demo Organization',
          slug: 'demo-org',
        });
        setTenant(newTenant);
        setTenantId(newTenant.id);
      }
    } catch (err) {
      console.error('Failed to initialize tenant:', err);
      // Create a fallback tenant ID for demo purposes
      setTenantId('demo-tenant-id');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading USPTO Patent Drafting Tool...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-100 flex">
      <Sidebar />
      <div className="flex-1 flex flex-col">
        <Header tenant={tenant} />
        <main className="flex-1 overflow-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
