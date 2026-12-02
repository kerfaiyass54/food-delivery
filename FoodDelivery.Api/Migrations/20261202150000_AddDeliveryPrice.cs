using FoodDelivery.Api.Data;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace FoodDelivery.Api.Migrations;

[DbContext(typeof(FoodDeliveryDbContext))]
[Migration("20261202150000_AddDeliveryPrice")]
public partial class AddDeliveryPrice : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.AddColumn<decimal>(
            name: "Price",
            table: "Deliveries",
            type: "numeric(18,2)",
            precision: 18,
            scale: 2,
            nullable: true);

        migrationBuilder.AddCheckConstraint(
            name: "CK_Deliveries_Price_Positive_WhenSet",
            table: "Deliveries",
            sql: "\"Price\" IS NULL OR \"Price\" > 0");
    }

    protected override void Down(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.DropCheckConstraint(
            name: "CK_Deliveries_Price_Positive_WhenSet",
            table: "Deliveries");

        migrationBuilder.DropColumn(
            name: "Price",
            table: "Deliveries");
    }
}
