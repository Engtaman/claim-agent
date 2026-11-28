namespace HisMockApi.Models;

// Records = immutable data classes. They map 1:1 to the JSON files in data/synthetic.
// JSON uses snake_case (first_name); System.Text.Json maps it to PascalCase (FirstName).

public record Payer(string Id, string Name, string Country);

public record Plan(
    string Id,
    string PayerId,
    string Name,
    int CopayPercent,
    decimal AnnualLimit,
    List<string> PriorAuthCategories,
    List<string> ExcludedCategories);

public record Patient(
    string Id,
    string Mrn,
    string NationalId,
    string FirstName,
    string LastName,
    string Gender,
    DateOnly BirthDate,
    string Phone);

public record Coverage(
    string Id,
    string PatientId,
    string PayerId,
    string PlanId,
    string MemberId,
    DateOnly StartDate,
    DateOnly EndDate,
    string Status,
    decimal UsedAmountThisYear);

public record Diagnosis(string Code, string Description, bool Primary);

public record ServiceLine(
    int Line,
    string Code,
    string Description,
    string Category,
    int Quantity,
    decimal UnitPrice);

public record Encounter(
    string Id,
    string PatientId,
    string Type,
    string Department,
    DateOnly Date,
    string Physician,
    List<Diagnosis> Diagnoses,
    List<ServiceLine> Services,
    string? PriorAuthorizationNumber,
    decimal TotalAmount);

public record ApprovedService(string Code, int Quantity);

public record PriorAuthorization(
    string Number,
    string PatientId,
    string Status,                 // approved | pended | rejected
    List<ApprovedService> ApprovedServices,
    DateOnly ValidFrom,
    DateOnly ValidTo,
    string? PayerNote);

public record CatalogService(string Code, string Description, string Category, decimal UnitPrice);
public record CatalogDiagnosis(string Code, string Description);

public record Catalog(
    List<CatalogService> Services,
    List<CatalogDiagnosis> Diagnoses,
    Dictionary<string, List<string>> ServiceDiagnosisRules);
