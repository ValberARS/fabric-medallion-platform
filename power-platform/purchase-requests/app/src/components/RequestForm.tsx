import { useEffect, useState, type FormEvent } from 'react';
import { Sbi_purchaserequestsService } from '../generated/services/Sbi_purchaserequestsService';
import { BudgetPanel } from './BudgetPanel';
import { loadBudgetPosition, Status, type BudgetPosition, type CostCenter } from '../lib/budget';

interface Props { costCenters: CostCenter[]; onCreated: (number: string, submitted: boolean) => void; }

interface Draft { title: string; costCenterId: string; amount: string; vendor: string; neededBy: string; justification: string; }
const empty: Draft = { title: '', costCenterId: '', amount: '', vendor: '', neededBy: '', justification: '' };

export function RequestForm({ costCenters, onCreated }: Props) {
  const [draft, setDraft] = useState<Draft>(empty);
  // Budget lookup result, tagged with the cost center it belongs to; loading = a cost center is picked but its result has not arrived.
  const [budget, setBudget] = useState<{ ccId: string; position?: BudgetPosition; error?: string }>();
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string>();

  const costCenter = costCenters.find((c) => c.sbi_costcenterid === draft.costCenterId);
  const amount = Number(draft.amount) || 0;
  const current = costCenter && budget?.ccId === costCenter.sbi_costcenterid ? budget : undefined;
  const loading = !!costCenter && !current;
  const position = costCenter ? current?.position ?? budget?.position : undefined; // keep the previous figures (dimmed) while loading

  useEffect(() => {
    if (!costCenter) return;
    let cancelled = false;
    const ccId = costCenter.sbi_costcenterid;
    loadBudgetPosition(costCenter)
      .then((p) => { if (!cancelled) setBudget({ ccId, position: p }); })
      .catch((e: Error) => { if (!cancelled) setBudget({ ccId, error: e.message }); });
    return () => { cancelled = true; };
  }, [costCenter]);

  const set = (k: keyof Draft) => (e: { target: { value: string } }) => setDraft({ ...draft, [k]: e.target.value });
  const valid = draft.title.trim() && costCenter && amount > 0 && draft.justification.trim();

  async function save(submit: boolean) {
    if (!valid || !costCenter) return;
    setSaving(true); setSaveError(undefined);
    // Lookups are set through the navigation property with @odata.bind; the flow fills the budget snapshot on submit.
    const record = {
      sbi_name: draft.title.trim(),
      sbi_amount: amount,
      sbi_vendor: draft.vendor.trim() || undefined,
      sbi_neededby: draft.neededBy || undefined,
      sbi_justification: draft.justification.trim(),
      sbi_status: submit ? Status.Submitted : Status.Draft,
      'sbi_CostCenter@odata.bind': `/sbi_costcenters(${costCenter.sbi_costcenterid})`,
    };
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const r = await Sbi_purchaserequestsService.create(record as any);
    setSaving(false);
    if (!r.success) { setSaveError(r.error?.message ?? 'Could not save the request.'); return; }
    setDraft(empty);
    onCreated(r.data?.sbi_requestnumber ?? '', submit);
  }

  function onSubmit(e: FormEvent) { e.preventDefault(); void save(true); }

  return (
    <div className="split">
      <form className="card form" onSubmit={onSubmit}>
        <h2>New purchase request</h2>
        <label>What do you need?
          <input value={draft.title} onChange={set('title')} maxLength={200} required placeholder="e.g. Aluminium tubing for frame prototypes" />
        </label>
        <div className="row">
          <label>Cost center
            <select value={draft.costCenterId} onChange={set('costCenterId')} required>
              <option value="">Select…</option>
              {costCenters.map((c) => <option key={c.sbi_costcenterid} value={c.sbi_costcenterid}>{c.sbi_name.startsWith(c.sbi_code) ? c.sbi_name : `${c.sbi_code} · ${c.sbi_name}`}</option>)}
            </select>
          </label>
          <label>Amount (USD)
            <input type="number" inputMode="decimal" min="0.01" step="0.01" value={draft.amount} onChange={set('amount')} required placeholder="0.00" />
          </label>
        </div>
        <div className="row">
          <label>Vendor
            <input value={draft.vendor} onChange={set('vendor')} maxLength={200} placeholder="Optional" />
          </label>
          <label>Needed by
            <input type="date" value={draft.neededBy} onChange={set('neededBy')} />
          </label>
        </div>
        <label>Justification
          <textarea value={draft.justification} onChange={set('justification')} rows={4} required placeholder="Why is this purchase needed now?" />
        </label>
        {costCenter && <p className="hint">Owner: {costCenter.sbi_owneremail}{costCenter.sbi_spendcategory ? ` · spend category ${costCenter.sbi_spendcategory}` : ''}</p>}
        {saveError && <p className="error">{saveError}</p>}
        <div className="actions">
          <button type="button" className="secondary" disabled={!valid || saving} onClick={() => void save(false)}>Save draft</button>
          <button type="submit" disabled={!valid || saving}>{saving ? 'Sending…' : 'Submit for approval'}</button>
        </div>
      </form>
      <BudgetPanel position={position} loading={loading} error={current?.error} amount={amount} />
    </div>
  );
}
