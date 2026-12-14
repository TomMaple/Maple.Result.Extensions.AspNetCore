using System.Text.Json.Serialization;

namespace Maple.Result.Extensions.AspNetCore.Tests.Functional.TestingInfrastructure.Application.Models;

public sealed record TestValue
{
    #region constructors

    public TestValue(int id, string name)
    {
        Id = id;
        Name = name;
    }

    #endregion

    [JsonPropertyName("id")]
    public int Id { get; init; }

    [JsonPropertyName("name")]
    public string Name { get; init; }
}
