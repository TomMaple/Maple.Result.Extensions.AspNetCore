using Maple.Result.Extensions.AspNetCore.Configuration;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using System;
using System.Net.Http;
using System.Threading.Tasks;

namespace Maple.Result.Extensions.AspNetCore.Tests.Functional.TestingInfrastructure.Application;

/// <summary>
///     Starts an in-memory ASP.NET Core application hosting the <see cref="Controllers.ResultsController" />.
/// </summary>
internal sealed class TestApplicationFactory : IAsyncDisposable
{
    #region read-only fields

    private readonly WebApplication _application;

    #endregion

    #region constructors

    private TestApplicationFactory(WebApplication application)
    {
        _application = application;
    }

    #endregion

    internal static async Task<TestApplicationFactory> CreateAsync(
        Action<ResultMappingOptions>? configureResultMapping = null)
    {
        var builder = WebApplication.CreateSlimBuilder();
        builder.WebHost.UseTestServer();
        builder.Logging.ClearProviders();

        builder.Services
            .AddControllers()
            .AddApplicationPart(typeof(TestApplicationFactory).Assembly);

        if (configureResultMapping is not null)
            builder.Services.ConfigureResultMapping(configureResultMapping);

        var application = builder.Build();
        application.MapControllers();

        await application.StartAsync();

        return new TestApplicationFactory(application);
    }

    internal HttpClient CreateClient()
    {
        return _application.GetTestClient();
    }

    public async ValueTask DisposeAsync()
    {
        await _application.StopAsync();
        await _application.DisposeAsync();
    }
}
