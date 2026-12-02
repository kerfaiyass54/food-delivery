using FoodDelivery.Api.Data;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace FoodDelivery.Api.Migrations;

[DbContext(typeof(FoodDeliveryDbContext))]
[Migration("20261202143000_DetachDeliveriesFromOrders")]
public sealed class DetachDeliveriesFromOrders : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.AddColumn<int>(
            name: "OwnerId",
            table: "Deliveries",
            type: "integer",
            nullable: true);

        // Preserve ownership for legacy deliveries where the former order can be traced
        // through its chef to a restaurant. The new model does not retain an order reference.
        migrationBuilder.Sql(
            "UPDATE \"Deliveries\" AS d " +
            "SET \"OwnerId\" = r.\"OwnerId\" " +
            "FROM \"Orders\" AS o " +
            "INNER JOIN \"Chefs\" AS c ON c.\"Id\" = o.\"ChefId\" " +
            "INNER JOIN \"Restaurants\" AS r ON r.\"Id\" = c.\"RestaurantId\" " +
            "WHERE d.\"OrderId\" = o.\"Id\";");

        migrationBuilder.DropForeignKey(
            name: "FK_Deliveries_Orders_OrderId",
            table: "Deliveries");

        migrationBuilder.DropIndex(
            name: "IX_Deliveries_OrderId",
            table: "Deliveries");

        migrationBuilder.DropColumn(
            name: "OrderId",
            table: "Deliveries");

        migrationBuilder.CreateIndex(
            name: "IX_Deliveries_OwnerId",
            table: "Deliveries",
            column: "OwnerId");

        migrationBuilder.AddForeignKey(
            name: "FK_Deliveries_Owners_OwnerId",
            table: "Deliveries",
            column: "OwnerId",
            principalTable: "Owners",
            principalColumn: "Id",
            onDelete: ReferentialAction.Restrict);
    }

    protected override void Down(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.DropForeignKey(
            name: "FK_Deliveries_Owners_OwnerId",
            table: "Deliveries");

        migrationBuilder.DropIndex(
            name: "IX_Deliveries_OwnerId",
            table: "Deliveries");

        migrationBuilder.AddColumn<int>(
            name: "OrderId",
            table: "Deliveries",
            type: "integer",
            nullable: false,
            defaultValue: 0);

        migrationBuilder.CreateIndex(
            name: "IX_Deliveries_OrderId",
            table: "Deliveries",
            column: "OrderId",
            unique: true);

        migrationBuilder.AddForeignKey(
            name: "FK_Deliveries_Orders_OrderId",
            table: "Deliveries",
            column: "OrderId",
            principalTable: "Orders",
            principalColumn: "Id",
            onDelete: ReferentialAction.Restrict);

        migrationBuilder.DropColumn(
            name: "OwnerId",
            table: "Deliveries");
    }
}
