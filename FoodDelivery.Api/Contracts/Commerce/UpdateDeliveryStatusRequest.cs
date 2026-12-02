using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Contracts.Commerce;

public sealed record UpdateDeliveryStatusRequest(
    [Required] string Status);
