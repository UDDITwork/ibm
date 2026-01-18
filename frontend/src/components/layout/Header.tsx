import { User, Bell } from 'lucide-react';
import type { Tenant } from '../../types';

interface HeaderProps {
  tenant: Tenant | null;
}

export default function Header({ tenant }: HeaderProps) {
  return (
    <header className="h-16 bg-white border-b border-gray-200 flex items-center justify-between px-6">
      <div>
        <h1 className="text-lg font-semibold text-gray-900">USPTO Patent Drafting Tool</h1>
        {tenant && (
          <p className="text-sm text-gray-500">{tenant.name}</p>
        )}
      </div>

      <div className="flex items-center gap-4">
        <button className="p-2 text-gray-500 hover:text-gray-700 hover:bg-gray-100 rounded-lg transition-colors">
          <Bell className="h-5 w-5" />
        </button>
        <div className="flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-gray-100 cursor-pointer transition-colors">
          <div className="h-8 w-8 bg-primary-100 text-primary-600 rounded-full flex items-center justify-center">
            <User className="h-5 w-5" />
          </div>
          <span className="text-sm font-medium text-gray-700">User</span>
        </div>
      </div>
    </header>
  );
}
