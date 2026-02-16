import { initCoreModule } from "./modules/core.js";
import { initFiscalModule } from "./modules/fiscal.js";
import { initReportsModule } from "./modules/reports.js";
import { initInvoicesModule } from "./modules/invoices.js";
import { initPayrollModule } from "./modules/payroll.js";
import { initInventoryModule } from "./modules/inventory.js";
import { initUsersModule } from "./modules/users.js";
import { initArModule } from "./modules/ar.js";

initCoreModule();
initFiscalModule();
initUsersModule();
initReportsModule();
initInvoicesModule();
initPayrollModule();
initInventoryModule();
initArModule();
