using FoodDelivery.Api.Data;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace FoodDelivery.Api.Migrations;

[DbContext(typeof(FoodDeliveryDbContext))]
[Migration("20261202150000_RemoveChefFromOrders")]
public sealed class RemoveChefFromOrders : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.DropForeignKey(
            name: "FK_Orders_Chefs_ChefId",
            table: "Orders");

        migrationBuilder.DropIndex(
            name: "IX_Orders_ChefId_Date",
            table: "Orders");

        migrationBuilder.DropIndex(
            name: "IX_Orders_ChefId",
            table: "Orders");

        migrationBuilder.DropColumn(
            name: "ChefId",
            table: "Orders");
    }

    protected override void Down(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.AddColumn<int>(
            name: "ChefId",
            table: "Orders",
            type: "integer",
            nullable: false,
            defaultValue: 0);

        migrationBuilder.CreateIndex(
            name: "IX_Orders_ChefId",
            table: "Orders",
            column: "ChefId");

        migrationBuilder.CreateIndex(
            name: "IX_Orders_ChefId_Date",
            table: "Orders",
            columns: new[] { "ChefId", "Date" });

        migrationBuilder.AddForeignKey(
            name: "FK_Orders_Chefs_ChefId",
            table: "Orders",
            column: "ChefId",
            principalTable: "Chefs",
            principalColumn: "Id",
            onDelete: ReferentialAction.Restrict);
    }
}
