using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Contracts.Commerce;

public sealed record CreateDeliveryManRequest(
    [property: Required, StringLength(150, MinimumLength = 2)] string Name,
    [property: Range(typeof(decimal), "0.01", "999999.99")] decimal Speed,
    [property: Range(typeof(decimal), "0", "9999999999999999.99")] decimal Price);
