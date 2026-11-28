using HisMockApi.Data;
using HisMockApi.Models;

namespace HisMockApi.Endpoints;

/// <summary>
/// All HIS endpoints, grouped by resource. Each MapXxx is like a Controller in MVC.
/// </summary>
public static class HisEndpoints
{
    public static void MapHisEndpoints(this WebApplication app)
    {
        MapPatients(app);
        MapEncounters(app);
        MapInsurance(app);
        MapCatalog(app);
        MapClaims(app);
    }

    private static void MapPatients(WebApplication app)
    {
        var g = app.MapGroup("/patients").WithTags("Patients");

        g.MapGet("/", (HisDataStore db) => db.Patients)
         .WithSummary("List all patients");

        g.MapGet("/{id}", (string id, HisDataStore db) =>
            db.Patients.FirstOrDefault(p => p.Id == id) is { } p
                ? Results.Ok(p)
                : Results.NotFound(new { error = $"Patient {id} not found" }))
         .WithSummary("Get a patient by ID");

        g.MapGet("/{id}/coverage", (string id, HisDataStore db) =>
            db.Coverages.FirstOrDefault(c => c.PatientId == id) is { } c
                ? Results.Ok(c)
                : Results.NotFound(new { error = $"No coverage for patient {id}" }))
         .WithSummary("Get the patient's insurance coverage");

        g.MapGet("/{id}/eligibility", (string id, DateOnly? serviceDate, HisDataStore db, EligibilityService svc) =>
        {
            if (db.Patients.All(p => p.Id != id))
                return Results.NotFound(new { error = $"Patient {id} not found" });
            var date = serviceDate ?? DateOnly.FromDateTime(DateTime.Today);
            return Results.Ok(svc.Check(id, date));
        })
         .WithSummary("Check insurance eligibility on a service date (default: today)");
    }

    private static void MapEncounters(WebApplication app)
    {
        var g = app.MapGroup("/encounters").WithTags("Encounters");

        g.MapGet("/", (string? patientId, HisDataStore db) =>
            patientId is null ? db.Encounters : db.Encounters.Where(e => e.PatientId == patientId))
         .WithSummary("List encounters (optionally filter by patientId)");

        g.MapGet("/{id}", (string id, HisDataStore db) =>
            db.Encounters.FirstOrDefault(e => e.Id == id) is { } e
                ? Results.Ok(e)
                : Results.NotFound(new { error = $"Encounter {id} not found" }))
         .WithSummary("Get an encounter with its diagnoses and service lines");
    }

    private static void MapInsurance(WebApplication app)
    {
        var g = app.MapGroup("/insurance").WithTags("Insurance");

        g.MapGet("/payers", (HisDataStore db) => db.Payers).WithSummary("List payers");

        g.MapGet("/plans/{id}", (string id, HisDataStore db) =>
            db.Plans.FirstOrDefault(p => p.Id == id) is { } p
                ? Results.Ok(p)
                : Results.NotFound(new { error = $"Plan {id} not found" }))
         .WithSummary("Get plan rules: copay, annual limit, prior-auth and excluded categories");

        g.MapGet("/prior-authorizations/{number}", (string number, HisDataStore db) =>
            db.PriorAuthorizations.FirstOrDefault(a => a.Number == number) is { } a
                ? Results.Ok(a)
                : Results.NotFound(new { error = $"Prior authorization {number} not found" }))
         .WithSummary("Get a prior authorization: status, approved services, validity");
    }

    private static void MapCatalog(WebApplication app)
    {
        var g = app.MapGroup("/catalog").WithTags("Catalog");
        g.MapGet("/services", (HisDataStore db) => db.Catalog.Services).WithSummary("Service catalog");
        g.MapGet("/diagnoses", (HisDataStore db) => db.Catalog.Diagnoses).WithSummary("ICD-10 diagnoses");
        g.MapGet("/service-diagnosis-rules", (HisDataStore db) => db.Catalog.ServiceDiagnosisRules)
         .WithSummary("Which diagnoses justify which services");
    }

    private static void MapClaims(WebApplication app)
    {
        var g = app.MapGroup("/claims").WithTags("Claims");

        // Mock "send to payer". In Phase 5 the agent calls this only after human approval.
        g.MapPost("/", (ClaimSubmission body, HisDataStore db) =>
        {
            if (db.Encounters.All(e => e.Id != body.EncounterId))
                return Results.BadRequest(new { error = $"Encounter {body.EncounterId} not found" });

            var claimId = $"CLM-{DateTime.UtcNow:yyyyMMddHHmmss}-{Random.Shared.Next(1000, 9999)}";
            var claim = new SubmittedClaim(claimId, body.EncounterId, DateTime.UtcNow, "received", body.Claim);
            db.SubmittedClaims[claimId] = claim;
            return Results.Created($"/claims/{claimId}", claim);
        })
         .WithSummary("Submit a claim to the (mock) payer");

        g.MapGet("/", (HisDataStore db) => db.SubmittedClaims.Values.OrderByDescending(c => c.ReceivedAt))
         .WithSummary("List submitted claims");
    }
}
