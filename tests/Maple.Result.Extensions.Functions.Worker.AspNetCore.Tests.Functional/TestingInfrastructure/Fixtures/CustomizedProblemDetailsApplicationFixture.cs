using Microsoft.AspNetCore.Http;
using System;

namespace Maple.Result.Extensions.Functions.Worker.AspNetCore.Tests.Functional.TestingInfrastructure.Fixtures;

public sealed class CustomizedProblemDetailsApplicationFixture : TestApplicationFixture
{
    #region consts

    internal const string ExtensionName = "customized";

    #endregion

    private protected override Action<ProblemDetailsContext>? CustomizeProblemDetails =>
        context => context.ProblemDetails.Extensions[ExtensionName] = true;
}
