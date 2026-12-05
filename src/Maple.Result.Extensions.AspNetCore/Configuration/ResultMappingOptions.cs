using Microsoft.AspNetCore.Mvc;
using System;
using System.Collections.Generic;

namespace Maple.Result.Extensions.AspNetCore.Configuration;

/// <summary>
///     Represents the options for configuring result mappings.
/// </summary>
public class ResultMappingOptions
{
    /// <summary>
    ///     Gets the list of custom mappings for mapping errors to <see cref="ActionResult" />.
    /// </summary>
    public List<Func<Error, ControllerBase, ActionResult?>> ErrorMappings { get; } = [];
}
