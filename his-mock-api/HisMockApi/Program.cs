using HisMockApi.Data;
using HisMockApi.Endpoints;

var builder = WebApplication.CreateBuilder(args);

// ---- Configuration: where the synthetic JSON lives (relative to this project folder) ----
var dataPath = Path.GetFullPath(
    Path.Combine(builder.Environment.ContentRootPath, builder.Configuration["DataPath"] ?? "../../data/synthetic"));

// ---- Dependency injection ----
builder.Services.AddSingleton(new HisDataStore(dataPath));   // loaded once, shared
builder.Services.AddSingleton<EligibilityService>();

// snake_case JSON in responses, same as the data files
builder.Services.ConfigureHttpJsonOptions(o =>
{
    o.SerializerOptions.PropertyNamingPolicy = HisDataStore.JsonOptions.PropertyNamingPolicy;
    o.SerializerOptions.WriteIndented = true;
});

builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen(c =>
    c.SwaggerDoc("v1", new() { Title = "Mock HIS API", Version = "v1",
        Description = "Synthetic hospital information system for the Claim Agent project" }));

var app = builder.Build();

// Swagger always on: this is a demo/mock service
app.UseSwagger();
app.UseSwaggerUI();

app.MapGet("/health", () => Results.Ok(new { status = "healthy", service = "his-mock-api" }))
   .WithTags("Health");

app.MapHisEndpoints();

app.Run();
