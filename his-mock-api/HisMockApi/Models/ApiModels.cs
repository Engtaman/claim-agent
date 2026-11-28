namespace HisMockApi.Models;

// Shapes returned by computed endpoints (not stored in the JSON files).

public record EligibilityResult(
    string PatientId,
    DateOnly ServiceDate,
    bool Eligible,
    string Reason,
    string? CoverageId,
    string? MemberId,
    string? PayerName,
    string? PlanId,
    string? PlanName,
    int? CopayPercent,
    decimal? AnnualLimit,
    decimal? UsedAmountThisYear,
    decimal? RemainingLimit);

public record ClaimSubmission(string EncounterId, object? Claim);

public record SubmittedClaim(
    string ClaimId,
    string EncounterId,
    DateTime ReceivedAt,
    string Status,
    object? Claim);
