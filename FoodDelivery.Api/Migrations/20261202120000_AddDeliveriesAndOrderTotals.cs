using System;
using FoodDelivery.Api.Data;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace FoodDelivery.Api.Migrations;

[DbContext(typeof(FoodDeliveryDbContext))]
[Migration("20261202120000_AddDeliveriesAndOrderTotals")]
public partial class AddDeliveriesAndOrderTotals : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.AddColumn<decimal>(
            name: "TotalPrice",
            table: "Orders",
            type: "numeric(18,2)",
            precision: 18,
            scale: 2,
            nullable: false,
            defaultValue: 0m);

        // Backfill existing orders using the product prices and quantities currently recorded.
        migrationBuilder.Sql(@"UPDATE ""Orders"" AS o
            SET ""TotalPrice"" = COALESCE((
                SELECT SUM(COALESCE(p.""Price"", 0) * op.""Quantity"")
                FROM ""OrderProducts"" AS op
                INNER JOIN ""Products"" AS p ON p.""Id"" = op.""ProductId""
                WHERE op.""OrderId"" = o.""Id""
            ), 0);");

        migrationBuilder.CreateTable(
            name: "DeliveryMen",
            columns: table => new
            {
                Id = table.Column<int>(type: "integer", nullable: false)
                    .Annotation("Npgsql:ValueGenerationStrategy", Npgsql.EntityFrameworkCore.PostgreSQL.Metadata.NpgsqlValueGenerationStrategy.IdentityByDefaultColumn),
                Name = table.Column<string>(type: "character varying(150)", maxLength: 150, nullable: false),
                Speed = table.Column<decimal>(type: "numeric(8,2)", precision: 8, scale: 2, nullable: false),
                Price = table.Column<decimal>(type: "numeric(18,2)", precision: 18, scale: 2, nullable: false)
            },
            constraints: table => table.PrimaryKey("PK_DeliveryMen", x => x.Id));

        migrationBuilder.CreateTable(
            name: "Deliveries",
            columns: table => new
            {
                Id = table.Column<int>(type: "integer", nullable: false)
                    .Annotation("Npgsql:ValueGenerationStrategy", Npgsql.EntityFrameworkCore.PostgreSQL.Metadata.NpgsqlValueGenerationStrategy.IdentityByDefaultColumn),
                Date = table.Column<DateTimeOffset>(type: "timestamp with time zone", nullable: false),
                Status = table.Column<string>(type: "character varying(20)", maxLength: 20, nullable: false),
                FoodOrderId = table.Column<int>(type: "integer", nullable: false),
                DeliveryManId = table.Column<int>(type: "integer", nullable: false)
            },
            constraints: table =>
            {
                table.PrimaryKey("PK_Deliveries", x => x.Id);
                table.ForeignKey(
                    name: "FK_Deliveries_DeliveryMen_DeliveryManId",
                    column: x => x.DeliveryManId,
                    principalTable: "DeliveryMen",
                    principalColumn: "Id",
                    onDelete: ReferentialAction.Restrict);
                table.ForeignKey(
                    name: "FK_Deliveries_Orders_FoodOrderId",
                    column: x => x.FoodOrderId,
                    principalTable: "Orders",
                    principalColumn: "Id",
                    onDelete: ReferentialAction.Restrict);
            });

        migrationBuilder.CreateIndex(
            name: "IX_Deliveries_DeliveryManId",
            table: "Deliveries",
            column: "DeliveryManId");

        migrationBuilder.CreateIndex(
            name: "IX_Deliveries_FoodOrderId",
            table: "Deliveries",
            column: "FoodOrderId",
            unique: true);

        migrationBuilder.CreateIndex(
            name: "IX_DeliveryMen_Name",
            table: "DeliveryMen",
            column: "Name");

        migrationBuilder.CreateIndex(
            name: "IX_Orders_ClientId_Date",
            table: "Orders",
            columns: new[] { "ClientId", "Date" });

        migrationBuilder.CreateIndex(
            name: "IX_Orders_ChefId_Date",
            table: "Orders",
            columns: new[] { "ChefId", "Date" });

        migrationBuilder.InsertData(
            table: "DeliveryMen",
            columns: new[] { "Id", "Name", "Speed", "Price" },
            values: new object[,]
            {
                { 1, "Alex Morgan", 25.00m, 4.50m },
                { 2, "Sam Taylor", 30.00m, 5.00m },
                { 3, "Jordan Lee", 22.00m, 4.00m }
            });

        // Explicit seed IDs must advance the PostgreSQL identity sequence.
        migrationBuilder.Sql(@"SELECT setval(
            pg_get_serial_sequence('""DeliveryMen""', 'Id'),
            GREATEST((SELECT COALESCE(MAX(""Id""), 1) FROM ""DeliveryMen""), 1),
            true
        );");
    }

    protected override void Down(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.DropIndex(name: "IX_Orders_ClientId_Date", table: "Orders");
        migrationBuilder.DropIndex(name: "IX_Orders_ChefId_Date", table: "Orders");

        migrationBuilder.DeleteData(
            table: "DeliveryMen",
            keyColumn: "Id",
            keyValues: new object[] { 1, 2, 3 });

        migrationBuilder.DropTable(name: "Deliveries");
        migrationBuilder.DropTable(name: "DeliveryMen");
        migrationBuilder.DropColumn(name: "TotalPrice", table: "Orders");
    }
}
