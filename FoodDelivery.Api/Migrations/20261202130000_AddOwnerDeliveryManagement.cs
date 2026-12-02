using FoodDelivery.Api.Data;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;
#nullable disable
namespace FoodDelivery.Api.Migrations;
[DbContext(typeof(FoodDeliveryDbContext))]
[Migration("20261202130000_AddOwnerDeliveryManagement")]
public sealed class AddOwnerDeliveryManagement : Migration
{
 protected override void Up(MigrationBuilder m)
 {
  m.CreateTable(name:"DeliveryMen",columns:t=>new {
   Id=t.Column<int>(type:"integer",nullable:false).Annotation("Npgsql:ValueGenerationStrategy",Npgsql.EntityFrameworkCore.PostgreSQL.Metadata.NpgsqlValueGenerationStrategy.IdentityByDefaultColumn),
   Name=t.Column<string>(type:"character varying(150)",maxLength:150,nullable:false),
   Speed=t.Column<decimal>(type:"numeric(8,2)",precision:8,scale:2,nullable:false),
   Price=t.Column<decimal>(type:"numeric(18,2)",precision:18,scale:2,nullable:false),
   IsAvailable=t.Column<bool>(type:"boolean",nullable:false,defaultValue:true)
  },constraints:t=>{\n   t.PrimaryKey("PK_DeliveryMen",x=>x.Id);\n   t.CheckConstraint("CK_DeliveryMen_Speed_Positive", "\\\"Speed\\\" > 0");\n   t.CheckConstraint("CK_DeliveryMen_Price_NonNegative", "\\\"Price\\\" >= 0");\n  });
  m.CreateTable(name:"Deliveries",columns:t=>new {
   Id=t.Column<int>(type:"integer",nullable:false).Annotation("Npgsql:ValueGenerationStrategy",Npgsql.EntityFrameworkCore.PostgreSQL.Metadata.NpgsqlValueGenerationStrategy.IdentityByDefaultColumn),
   Date=t.Column<DateTimeOffset>(type:"timestamp with time zone",nullable:false),
   Status=t.Column<string>(type:"character varying(20)",maxLength:20,nullable:false),
   OrderId=t.Column<int>(type:"integer",nullable:false),
   DeliveryManId=t.Column<int>(type:"integer",nullable:false)
  },constraints:t=>{
   t.PrimaryKey("PK_Deliveries",x=>x.Id);
   t.ForeignKey("FK_Deliveries_Orders_OrderId",x=>x.OrderId,"Orders","Id",onDelete:ReferentialAction.Restrict);
   t.ForeignKey("FK_Deliveries_DeliveryMen_DeliveryManId",x=>x.DeliveryManId,"DeliveryMen","Id",onDelete:ReferentialAction.Restrict);
  });
  m.CreateIndex("IX_DeliveryMen_Name","DeliveryMen","Name");
  m.CreateIndex("IX_Orders_ChefId_Date","Orders",new[] {"ChefId","Date"});
  m.CreateIndex("IX_Deliveries_DeliveryManId","Deliveries","DeliveryManId");
  m.CreateIndex("IX_Deliveries_OrderId","Deliveries","OrderId",unique:true);
  m.CreateIndex("IX_Deliveries_Status","Deliveries","Status");
 }
 protected override void Down(MigrationBuilder m){m.DropTable("Deliveries");m.DropTable("DeliveryMen");}
}
