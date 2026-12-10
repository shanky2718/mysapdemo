import React, { useCallback, useEffect, useState } from 'react';
import { AuthProvider, useAuth } from './hooks/useAuth';
import { AppShell, NavPageKey } from './layouts/AppShell';
import { apiRequest } from './services/api';
import { LoginPage } from './pages/LoginPage';
import { ExecutiveOverviewPage } from './pages/ExecutiveOverviewPage';
import { LiveMonitoringPage } from './pages/LiveMonitoringPage';
import { SimulationPage } from './pages/SimulationPage';
import { WaterQualityPage } from './pages/WaterQualityPage';
import { OptimisationPage } from './pages/OptimisationPage';
import { ScenarioAnalysisPage } from './pages/ScenarioAnalysisPage';
import { OperatorApprovalPage } from './pages/OperatorApprovalPage';
import { ReportsPage } from './pages/ReportsPage';
import { SystemSettingsPage } from './pages/SystemSettingsPage';

const AuthenticatedWorkspace: React.FC = () => {
  const { user, loading } = useAuth();
  const [activePage, setActivePage] = useState<NavPageKey>('overview');
  const [refreshSignal, setRefreshSignal] = useState(0);
  const [pendingCount, setPendingCount] = useState(0);
  const [demoLoading, setDemoLoading] = useState(false);
  const [demoBanner, setDemoBanner] = useState<{
    message: string;
    steps: string[];
  } | null>(null);

  const refreshPendingCount = useCallback(async () => {
    if (!user) return;
    try {
      const res = await apiRequest<{ items: Array<{ approval_status: string }> }>('/approvals');
      setPendingCount(res.items.filter((i) => i.approval_status === 'pending').length);
    } catch {
      // ignore if unauthenticated
    }
  }, [user]);

  useEffect(() => {
    refreshPendingCount();
  }, [refreshPendingCount, refreshSignal]);

  const handleActivateDemo = async () => {
    setDemoLoading(true);
    try {
      const res = await apiRequest<{
        message: string;
        simulation_code: string;
        optimisation_code: string;
        walkthrough_steps: string[];
      }>('/demo/activate', { method: 'POST' });
      setDemoBanner({
        message: `${res.message} (${res.simulation_code}, ${res.optimisation_code})`,
        steps: res.walkthrough_steps,
      });
      setRefreshSignal((s) => s + 1);
    } finally {
      setDemoLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F4F7FA] text-sm font-medium text-slate-600">
        Initializing AquaOpt Enterprise Console...
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  return (
    <AppShell
      activePage={activePage}
      onNavigate={setActivePage}
      onActivateDemo={handleActivateDemo}
      demoLoading={demoLoading}
      pendingApprovalsCount={pendingCount}
    >
      {demoBanner && (
        <div className="mb-5 p-4 rounded-lg bg-[#0B1F35] text-white flex flex-wrap items-start justify-between gap-4 shadow-sm">
          <div className="space-y-1.5 text-xs">
            <div className="font-bold text-[#00B8A9] uppercase tracking-wider">
              Guided Demonstration Mode Active — {demoBanner.message}
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-x-6 gap-y-1 text-slate-200">
              {demoBanner.steps.map((st) => (
                <div key={st}>{st}</div>
              ))}
            </div>
          </div>
          <button
            onClick={() => setDemoBanner(null)}
            className="text-xs px-2.5 py-1 rounded border border-white/20 text-slate-200 hover:bg-white/10"
          >
            Dismiss
          </button>
        </div>
      )}

      {activePage === 'overview' && (
        <ExecutiveOverviewPage
          refreshSignal={refreshSignal}
          onAnalysisCompleted={() => setRefreshSignal((s) => s + 1)}
        />
      )}
      {activePage === 'monitoring' && <LiveMonitoringPage />}
      {activePage === 'simulation' && <SimulationPage />}
      {activePage === 'water_quality' && <WaterQualityPage />}
      {activePage === 'optimisation' && (
        <OptimisationPage onOptimisationCreated={() => setRefreshSignal((s) => s + 1)} />
      )}
      {activePage === 'scenarios' && <ScenarioAnalysisPage />}
      {activePage === 'approval' && (
        <OperatorApprovalPage onDecisionMade={() => setRefreshSignal((s) => s + 1)} />
      )}
      {activePage === 'reports' && <ReportsPage />}
      {activePage === 'settings' && <SystemSettingsPage />}
    </AppShell>
  );
};

export function App() {
  return (
    <AuthProvider>
      <AuthenticatedWorkspace />
    </AuthProvider>
  );
}

export default App;
