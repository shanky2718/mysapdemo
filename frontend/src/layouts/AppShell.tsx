import React, { useState } from 'react';
import {
  Activity,
  BarChart3,
  Bell,
  CheckSquare,
  Cpu,
  Droplets,
  FileText,
  FlaskConical,
  GitCompare,
  LayoutDashboard,
  LogOut,
  Menu,
  PlayCircle,
  Settings,
  Sliders,
  X,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

export type NavPageKey =
  | 'overview'
  | 'monitoring'
  | 'simulation'
  | 'water_quality'
  | 'optimisation'
  | 'scenarios'
  | 'approval'
  | 'reports'
  | 'settings';

interface AppShellProps {
  activePage: NavPageKey;
  onNavigate: (page: NavPageKey) => void;
  onActivateDemo: () => Promise<void>;
  demoLoading: boolean;
  pendingApprovalsCount: number;
  children: React.ReactNode;
}

const NAV_ITEMS: Array<{ key: NavPageKey; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { key: 'overview', label: 'Executive Overview', icon: LayoutDashboard },
  { key: 'monitoring', label: 'Live Monitoring', icon: Activity },
  { key: 'simulation', label: 'Cooling Tower Simulation', icon: Sliders },
  { key: 'water_quality', label: 'Water Quality', icon: FlaskConical },
  { key: 'optimisation', label: 'Optimisation Engine', icon: Cpu },
  { key: 'scenarios', label: 'Scenario Analysis', icon: GitCompare },
  { key: 'approval', label: 'Operator Approval', icon: CheckSquare },
  { key: 'reports', label: 'Reports & Analytics', icon: FileText },
  { key: 'settings', label: 'System Settings', icon: Settings },
];

export const AppShell: React.FC<AppShellProps> = ({
  activePage,
  onNavigate,
  onActivateDemo,
  demoLoading,
  pendingApprovalsCount,
  children,
}) => {
  const { user, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);

  const activeTitle = NAV_ITEMS.find((i) => i.key === activePage)?.label || 'AquaOpt';

  return (
    <div className="min-h-screen flex bg-[#F4F7FA] text-[#172B3A]">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Left Sidebar (#0B1F35) */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-[#0B1F35] text-white flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="px-5 py-5 border-b border-white/10 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-[#0875C9] flex items-center justify-center shadow-sm">
              <Droplets className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="text-base font-bold tracking-wide text-white">AQUAOPT</div>
              <div className="text-[11px] text-[#00B8A9] font-medium">Cooling Water Suite</div>
            </div>
          </div>
          <button
            className="lg:hidden text-slate-300 hover:text-white"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activePage === item.key;
            return (
              <button
                key={item.key}
                onClick={() => {
                  onNavigate(item.key);
                  setSidebarOpen(false);
                }}
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-md text-sm font-medium transition-colors ${
                  active
                    ? 'bg-[#0875C9] text-white shadow-sm'
                    : 'text-slate-300 hover:bg-white/10 hover:text-white'
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon className="w-4 h-4 shrink-0" />
                  <span className="truncate">{item.label}</span>
                </span>
                {item.key === 'approval' && pendingApprovalsCount > 0 && (
                  <span className="ml-2 px-1.5 py-0.5 text-[10px] font-bold rounded-full bg-[#E8A33B] text-[#0B1F35]">
                    {pendingApprovalsCount}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-white/10 text-xs text-slate-400 space-y-1">
          <div className="flex items-center gap-2 text-slate-200 font-medium">
            <BarChart3 className="w-3.5 h-3.5 text-[#00B8A9]" />
            <span>DC-BLR-01 Cooling Plant</span>
          </div>
          <p className="text-[11px] leading-snug text-slate-400">
            Human-in-the-loop advisory platform. No automatic valve control.
          </p>
        </div>
      </aside>

      {/* Main Content Column */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="sticky top-0 z-20 bg-white border-b border-slate-200 px-4 lg:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              className="lg:hidden p-1.5 rounded border border-slate-200 text-slate-700"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="w-5 h-5" />
            </button>
            <div>
              <h1 className="text-lg font-semibold text-[#172B3A] leading-tight">{activeTitle}</h1>
              <p className="text-xs text-slate-500 hidden sm:block">
                Intelligent Water Management for Sustainable Data Centre Cooling
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 flex-wrap">
            {/* Persistent Demo Environment Banner */}
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-semibold bg-[#FFF6E5] text-[#9A5B00] border border-[#E8A33B]/50">
              <span className="w-2 h-2 rounded-full bg-[#E8A33B]" />
              DEMO ENVIRONMENT | SIMULATED DATA
            </span>

            {/* System status indicator */}
            <span className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-medium bg-[#159B72]/10 text-[#159B72] border border-[#159B72]/30">
              <span className="w-2 h-2 rounded-full bg-[#159B72]" />
              System Online
            </span>

            {/* Guided Demo Mode button */}
            <button
              onClick={onActivateDemo}
              disabled={demoLoading}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold bg-[#00B8A9] hover:bg-[#009c8f] text-white transition-colors disabled:opacity-60"
              title="Populate predefined peak cooling scenario across simulation, optimisation & approval"
            >
              <PlayCircle className="w-3.5 h-3.5" />
              {demoLoading ? 'Populating...' : 'DEMO MODE'}
            </button>

            {/* Notifications */}
            <div className="relative">
              <button
                onClick={() => setNotifOpen((v) => !v)}
                className="relative p-2 rounded-md border border-slate-200 text-slate-600 hover:bg-slate-50"
                aria-label="Notifications"
              >
                <Bell className="w-4 h-4" />
                {pendingApprovalsCount > 0 && (
                  <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-[#D9534F] text-white text-[10px] font-bold flex items-center justify-center">
                    {pendingApprovalsCount}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-72 bg-white border border-slate-200 rounded-lg shadow-lg p-3 z-50 text-xs">
                  <div className="font-semibold text-[#172B3A] mb-1.5">Operational Notifications</div>
                  {pendingApprovalsCount > 0 ? (
                    <button
                      onClick={() => {
                        setNotifOpen(false);
                        onNavigate('approval');
                      }}
                      className="w-full text-left p-2 rounded bg-[#FFF6E5] border border-[#E8A33B]/40 text-[#9A5B00] hover:bg-[#FEF0D4]"
                    >
                      {pendingApprovalsCount} optimisation recommendation(s) awaiting operator sign-off.
                    </button>
                  ) : (
                    <div className="text-slate-500 py-1">No pending operator approvals.</div>
                  )}
                </div>
              )}
            </div>

            {/* Operator Profile + Logout */}
            <div className="flex items-center gap-2 pl-2 border-l border-slate-200">
              <div className="text-right hidden sm:block">
                <div className="text-xs font-semibold text-[#172B3A]">{user?.full_name}</div>
                <div className="text-[11px] uppercase tracking-wider text-slate-500">{user?.role}</div>
              </div>
              <button
                onClick={logout}
                className="p-2 rounded-md border border-slate-200 text-slate-600 hover:text-[#D9534F] hover:border-[#D9534F]/40"
                title="Sign out"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          </div>
        </header>

        {/* Main Workspace Body */}
        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
