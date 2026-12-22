// Live budget position of a cost center, computed exactly as the approval flow does:
// available = budget (Dataverse) - actual spend (Power BI model "Procurement Budget") - committed (other pending/approved requests).
import { PowerBIService } from '../generated/services/PowerBIService';
import { Sbi_budgetsService } from '../generated/services/Sbi_budgetsService';
import { Sbi_costcentersService } from '../generated/services/Sbi_costcentersService';
import { Sbi_purchaserequestsService } from '../generated/services/Sbi_purchaserequestsService';
import type { Sbi_budgets } from '../generated/models/Sbi_budgetsModel';
import type { Sbi_costcenters } from '../generated/models/Sbi_costcentersModel';
import type { Sbi_purchaserequests } from '../generated/models/Sbi_purchaserequestsModel';

export const WORKSPACE_ID = '00000000-0000-0000-0000-000000000013'; // Fabric workspace Data-Practice
export const MODEL_ID = '00000000-0000-0000-0000-000000000012'; // semantic model "Procurement Budget"

export const Status = { Draft: 612340001, Submitted: 612340002, Pending: 612340003, Approved: 612340004, Rejected: 612340005, Cancelled: 612340006 } as const;
export const StatusLabel: Record<number, string> = {
  612340001: 'Draft', 612340002: 'Submitted', 612340003: 'Pending approval', 612340004: 'Approved', 612340005: 'Rejected', 612340006: 'Cancelled',
};
export const LevelLabel: Record<number, string> = { 612340001: 'Cost center owner', 612340002: 'Finance director', 612340003: 'CFO' };

// Approval limits mirror the environment variables sbi_ApprovalLimitOwner / sbi_ApprovalLimitDirector read by the flow.
// The app only previews the route; the flow decides.
export const LIMIT_OWNER = 5000;
export const LIMIT_DIRECTOR = 50000;

export type CostCenter = Pick<Sbi_costcenters, 'sbi_costcenterid' | 'sbi_code' | 'sbi_name' | 'sbi_owneremail' | 'sbi_spendcategory'>;
export interface BudgetPosition { fiscalYear: number; budget: number; actual: number; committed: number; available: number; }

export const fiscalYear = () => new Date().getFullYear();

function fail(what: string, error?: { message?: string }): never {
  throw new Error(`${what}: ${error?.message ?? 'unknown error'}`);
}

export async function loadCostCenters(): Promise<CostCenter[]> {
  const r = await Sbi_costcentersService.getAll<CostCenter>({
    select: ['sbi_costcenterid', 'sbi_code', 'sbi_name', 'sbi_owneremail', 'sbi_spendcategory'],
    filter: 'statecode eq 0', orderBy: ['sbi_code asc'],
  });
  if (!r.success) fail('Cost centers', r.error);
  return r.data ?? [];
}

const daxString = (s: string) => s.replace(/"/g, '""');

export async function loadBudgetPosition(cc: CostCenter): Promise<BudgetPosition> {
  const fy = fiscalYear();
  const [budgetRes, committedRes, actualRes] = await Promise.all([
    Sbi_budgetsService.getAll<Pick<Sbi_budgets, 'sbi_amount'>>({
      select: ['sbi_amount'], filter: `_sbi_costcenter_value eq ${cc.sbi_costcenterid} and sbi_fiscalyear eq ${fy}`,
    }),
    Sbi_purchaserequestsService.getAll<Pick<Sbi_purchaserequests, 'sbi_amount'>>({
      select: ['sbi_amount'],
      filter: `_sbi_costcenter_value eq ${cc.sbi_costcenterid} and sbi_fiscalyear eq ${fy} and (sbi_status eq ${Status.Pending} or sbi_status eq ${Status.Approved})`,
    }),
    PowerBIService.ExecuteDatasetQuery(WORKSPACE_ID, MODEL_ID, {
      query: `EVALUATE ROW ( "Actual", CALCULATE ( [Actual Spend], 'Cost Center'[Cost Center Code] = "${daxString(cc.sbi_code)}", 'Fiscal Year'[Fiscal Year] = ${fy} ) )`,
    }),
  ]);
  if (!budgetRes.success) fail('Budget', budgetRes.error);
  if (!committedRes.success) fail('Committed requests', committedRes.error);
  if (!actualRes.success) fail('Actual spend (Power BI)', actualRes.error);
  const budget = (budgetRes.data ?? []).reduce((s, b) => s + (b.sbi_amount ?? 0), 0);
  const committed = (committedRes.data ?? []).reduce((s, p) => s + (p.sbi_amount ?? 0), 0);
  const row = (actualRes.data?.firstTableRows?.[0] ?? {}) as Record<string, unknown>;
  const actual = Number(row['[Actual]'] ?? 0);
  return { fiscalYear: fy, budget, actual, committed, available: budget - actual - committed };
}

export function expectedRoute(amount: number, available: number): string[] {
  if (amount > available || amount > LIMIT_DIRECTOR) return ['Cost center owner', 'Finance director', 'CFO'];
  if (amount > LIMIT_OWNER) return ['Cost center owner', 'Finance director'];
  return ['Cost center owner'];
}

export const money = (n: number | undefined, digits = 0) =>
  n === undefined || n === null ? '—' : n.toLocaleString('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: digits, minimumFractionDigits: digits });
