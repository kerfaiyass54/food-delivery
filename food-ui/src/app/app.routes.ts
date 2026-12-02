import { Routes } from '@angular/router';
import { authGuard } from './core/auth/auth.guard';
export const routes: Routes = [
 {path:'owner',canActivate:[authGuard],data:{roles:['owner','admin']},loadChildren:()=>import('./features/owner/owner.routes').then(m=>m.OWNER_ROUTES)},
 {path:'chef',canActivate:[authGuard],data:{roles:['chef','admin']},loadChildren:()=>import('./features/chef/chef.routes').then(m=>m.CHEF_ROUTES)},
 {path:'client',canActivate:[authGuard],data:{roles:['client','admin']},loadChildren:()=>import('./features/client/client.routes').then(m=>m.CLIENT_ROUTES)},
 {path:'delivery-man',canActivate:[authGuard],data:{roles:['delivery-man','admin']},loadChildren:()=>import('./features/delivery-man/delivery-man.routes').then(m=>m.DELIVERY_MAN_ROUTES)},
 {path:'forbidden',loadComponent:()=>import('./shared/forbidden/forbidden.component').then(m=>m.ForbiddenComponent)},
 {path:'',pathMatch:'full',redirectTo:'owner/restaurant'},{path:'**',redirectTo:'owner/restaurant'}
];