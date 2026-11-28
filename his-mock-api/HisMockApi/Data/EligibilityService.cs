using HisMockApi.Models;

namespace HisMockApi.Data;

/// <summary>
/// Simulates an eligibility check (like an NPHIES CoverageEligibilityRequest):
/// is the patient covered on the service date, and by which plan?
/// </summary>
public class EligibilityService(HisDataStore store)
{
    public EligibilityResult Check(string patientId, DateOnly serviceDate)
    {
        var coverage = store.Coverages.FirstOrDefault(c => c.PatientId == patientId);
        if (coverage is null)
            return NotEligible(patientId, serviceDate, "No insurance coverage found for this patient");

        var plan = store.Plans.First(p => p.Id == coverage.PlanId);
        var payer = store.Payers.First(p => p.Id == coverage.PayerId);

        var inPeriod = serviceDate >= coverage.StartDate && serviceDate <= coverage.EndDate;
        var active = coverage.Status == "active";
        var eligible = inPeriod && active;

        var reason = eligible
            ? "Coverage is active on the service date"
            : $"Coverage is {coverage.Status} (valid {coverage.StartDate:yyyy-MM-dd} to {coverage.EndDate:yyyy-MM-dd})";

        return new EligibilityResult(
            patientId, serviceDate, eligible, reason,
            coverage.Id, coverage.MemberId, payer.Name, plan.Id, plan.Name,
            plan.CopayPercent, plan.AnnualLimit, coverage.UsedAmountThisYear,
            plan.AnnualLimit - coverage.UsedAmountThisYear);
    }

    private static EligibilityResult NotEligible(string patientId, DateOnly date, string reason) =>
        new(patientId, date, false, reason, null, null, null, null, null, null, null, null, null);
}
