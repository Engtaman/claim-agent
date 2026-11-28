using System.Collections.Concurrent;
using System.Text.Json;
using HisMockApi.Models;

namespace HisMockApi.Data;

/// <summary>
/// In-memory "database" loaded once from data/synthetic/*.json at startup.
/// Registered as a Singleton: read-only data shared by all requests.
/// </summary>
public class HisDataStore
{
    public static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,   // first_name <-> FirstName
        PropertyNameCaseInsensitive = true,
        WriteIndented = true
    };

    public IReadOnlyList<Payer> Payers { get; }
    public IReadOnlyList<Plan> Plans { get; }
    public IReadOnlyList<Patient> Patients { get; }
    public IReadOnlyList<Coverage> Coverages { get; }
    public IReadOnlyList<Encounter> Encounters { get; }
    public IReadOnlyList<PriorAuthorization> PriorAuthorizations { get; }
    public Catalog Catalog { get; }

    // Claims submitted by the agent (Phase 5). Thread-safe because many requests can write.
    public ConcurrentDictionary<string, SubmittedClaim> SubmittedClaims { get; } = new();

    public HisDataStore(string dataPath)
    {
        if (!Directory.Exists(dataPath))
            throw new DirectoryNotFoundException(
                $"Synthetic data folder not found: {dataPath}. Run data/scripts/generate_synthetic.py first.");

        Payers = Load<List<Payer>>(dataPath, "payers");
        Plans = Load<List<Plan>>(dataPath, "plans");
        Patients = Load<List<Patient>>(dataPath, "patients");
        Coverages = Load<List<Coverage>>(dataPath, "coverages");
        Encounters = Load<List<Encounter>>(dataPath, "encounters");
        PriorAuthorizations = Load<List<PriorAuthorization>>(dataPath, "prior_authorizations");
        Catalog = Load<Catalog>(dataPath, "catalog");
    }

    private static T Load<T>(string folder, string name)
    {
        var path = Path.Combine(folder, $"{name}.json");
        var json = File.ReadAllText(path);
        return JsonSerializer.Deserialize<T>(json, JsonOptions)
               ?? throw new InvalidDataException($"Could not read {path}");
    }
}
