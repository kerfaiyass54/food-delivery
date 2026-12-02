using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Contracts.Commerce;

public sealed record CreateDeliveryRequest(
    [property: Range(1, int.MaxValue)] int FoodOrderId,
    [property: Range(1, int.MaxValue)] int DeliveryManId);
