import { useEffect, useState } from 'react';
import { getContext } from '@microsoft/power-apps/app';
import { RequestForm } from './components/RequestForm';
import { MyRequests } from './components/MyRequests';
import { loadCostCenters, type CostCenter } from './lib/budget';
import './App.css';

type Tab = 'new' | 'mine';

export default function App() {
  const [tab, setTab] = useState<Tab>('new');
  const [costCenters, setCostCenters] = useState<CostCenter[]>([]);
  const [userId, setUserId] = useState<string>();
  const [userName, setUserName] = useState<string>();
  const [error, setError] = useState<string>();
  const [toast, setToast] = useState<string>();
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    loadCostCenters().then(setCostCenters).catch((e: Error) => setError(e.message));
    getContext().then((c) => { setUserId(c.user.systemUserId || undefined); setUserName(c.user.fullName); }).catch(() => undefined);
  }, []);

  function onCreated(number: string, submitted: boolean) {
    setToast(submitted ? `${number} submitted. The budget check runs now, and approvers get a Teams card.` : `${number} saved as a draft.`);
    setRefreshKey((k) => k + 1);
    setTab('mine');
    window.setTimeout(() => setToast(undefined), 6000);
  }

  return (
    <div className="shell">
      <header className="top">
        <div>
          <p className="eyebrow">Procurement</p>
          <h1>Purchase requests</h1>
        </div>
        {userName && <p className="who">{userName}</p>}
      </header>
      <nav className="tabs" role="tablist">
        <button role="tab" aria-selected={tab === 'new'} onClick={() => setTab('new')}>New request</button>
        <button role="tab" aria-selected={tab === 'mine'} onClick={() => setTab('mine')}>My requests</button>
      </nav>
      {toast && <p className="toast" role="status">{toast}</p>}
      {error && <p className="error">{error}</p>}
      <main>
        {tab === 'new'
          ? <RequestForm costCenters={costCenters} onCreated={onCreated} />
          : <MyRequests userId={userId} costCenters={costCenters} refreshKey={refreshKey} />}
      </main>
    </div>
  );
}
