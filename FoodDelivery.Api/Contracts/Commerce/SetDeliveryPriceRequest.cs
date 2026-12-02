using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Contracts.Commerce;

public sealed record SetDeliveryPriceRequest(
    [property: Range(typeof(decimal), "0.01", "9999999999999999.99")] decimal Price);
