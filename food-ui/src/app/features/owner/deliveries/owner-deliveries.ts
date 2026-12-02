import { ChangeDetectionStrategy,Component,computed,inject,signal } from '@angular/core';
import { DatePipe,DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { OwnerDeliveryService } from '../../../core/services/owner/owner-delivery.service';
import { DeliveryManSearchResult,OwnerOrder } from '../../../shared/models/owner-order.model';
@Component({selector:'app-owner-deliveries',standalone:true,imports:[DatePipe,DecimalPipe,FormsModule],templateUrl:'./owner-deliveries.html',styleUrl:'./owner-deliveries.css',changeDetection:ChangeDetectionStrategy.OnPush})
export class OwnerDeliveriesComponent {
 private readonly api=inject(OwnerDeliveryService);
 readonly orders=signal<OwnerOrder[]>([]); readonly deliveryMen=signal<DeliveryManSearchResult[]>([]);
 readonly loading=signal(true); readonly searching=signal(false); readonly assigning=signal<number|null>(null);
 readonly error=signal<string|null>(null); readonly success=signal<string|null>(null);
 readonly status=signal(''); readonly search=signal(''); readonly selectedOrder=signal<OwnerOrder|null>(null);
 readonly pendingOrders=computed(()=>this.orders().filter(x=>!x.delivery&&x.status.toLowerCase()!=='cancelled').length);
 readonly assignedOrders=computed(()=>this.orders().filter(x=>!!x.delivery).length);
 readonly revenue=computed(()=>this.orders().reduce((s,x)=>s+x.totalPrice,0));
 constructor(){void this.load();}
 async load(){this.loading.set(true);this.error.set(null);try{this.orders.set(await this.api.getOrders(this.status()));}catch{this.error.set('Unable to load restaurant orders.');}finally{this.loading.set(false);}}
 async filterStatus(v:string){this.status.set(v);await this.load();}
 async openAssignment(order:OwnerOrder){this.selectedOrder.set(order);this.search.set('');await this.findDeliveryMen();}
 async findDeliveryMen(){this.searching.set(true);try{this.deliveryMen.set(await this.api.searchDeliveryMen(this.search().trim()));}catch{this.error.set('Delivery-man search is unavailable.');}finally{this.searching.set(false);}}
 async assign(man:DeliveryManSearchResult){const order=this.selectedOrder();if(!order)return;this.assigning.set(order.id);this.error.set(null);this.success.set(null);
  try{const updated=await this.api.assign(order.id,man.id);this.orders.update(rows=>rows.map(x=>x.id===updated.id?updated:x));this.selectedOrder.set(null);this.success.set('Delivery assigned to '+man.name+' for order #'+order.id+'.');}
  catch(e:any){this.error.set(e?.error?.detail??'Could not assign delivery. Refresh and retry.');}finally{this.assigning.set(null);}}
 closeDialog(){this.selectedOrder.set(null);}
}
