# UTS AgriFlow

## Master Product Strategy, System Architecture & End-to-End Development Blueprint

| | |
|---|---|
| **Document** | AGF-ARCH-001 |
| **Version** | 1.1 |
| **Status** | Approved Architectural Baseline |
| **Product Owner** | Urodin Tech Systems (UTS) |
| **Product** | UTS AgriFlow |
| **Product Category** | Agricultural Commerce & Supply Chain Management Platform |
| **Initial Market** | Malawi |
| **Future Market** | Southern Africa and wider African markets |

---

## PART I — PRODUCT DEFINITION AND STRATEGIC DIRECTION

### 1. Product Overview

#### 1.1 Product Vision

UTS AgriFlow is a modular agricultural commerce and supply-chain management platform designed to connect agricultural producers, buyers, suppliers, cooperatives, commodity traders, processors, exporters, warehouses, transporters and agricultural development organisations.

The platform will digitise the commercial activities involved in agricultural trade, from discovering market opportunities and sourcing agricultural produce to procurement, aggregation, quality inspection, warehousing, transportation, delivery and financial reconciliation.

AgriFlow will combine two interconnected capabilities:

1. **Agricultural commerce:** Connecting agricultural participants and enabling commercial opportunities.
2. **Agricultural operations:** Providing the systems required to manage and execute agricultural transactions.

The product must be useful both as a marketplace and as an independent operational management platform.

A customer must not be forced to participate in the public marketplace to use procurement, warehousing or financial management capabilities.

#### 1.2 Product Positioning

**UTS AgriFlow**

*Connecting Agricultural Markets. Powering Agricultural Trade.*

AgriFlow is not simply an agricultural listing website, farmer registration system or commodity trading application.

It is an agricultural business platform that supports the complete commercial lifecycle of agricultural produce.

#### 1.3 The Problem We Are Addressing

Agricultural trade involves multiple participants and operational processes that frequently operate independently.

Examples include:

- Farmers looking for reliable buyers.
- Buyers struggling to source consistent quantities of produce.
- Cooperatives aggregating produce from members.
- Commodity traders managing purchases from multiple suppliers.
- Processors requiring consistent raw material supplies.
- Exporters requiring quality control and traceability.
- Warehouses managing incoming and outgoing commodities.
- Transporters coordinating collection and delivery.
- Agricultural programmes tracking farmer participation and commercial results.

A buyer requiring 100 metric tonnes of soybeans may need to source from several cooperatives and hundreds of individual farmers.

The commercial transaction involves much more than identifying suppliers.

AgriFlow will provide the infrastructure to manage this process through connected operational records.

#### 1.4 Product Principles

The following principles govern all product decisions:

1. **Modularity:** Customers select the capabilities they require.
2. **Interconnectivity:** Activated modules share relevant operational data.
3. **Flexibility:** Individual users and organisations can participate in different ways.
4. **Commercial practicality:** Features must solve real agricultural business problems.
5. **Operational accountability:** Important activities must be recorded and traceable.
6. **Accessibility:** The platform must work in environments with limited connectivity.
7. **Scalability:** Architecture must support growth without unnecessary complexity.
8. **Security:** Customer information must remain appropriately isolated.
9. **Affordability:** Infrastructure and subscription costs must reflect the initial market.
10. **Interoperability:** The platform must support external integrations.
11. **Data ownership:** Organisations must retain control over their operational records.
12. **Sustainability:** The business model must support ongoing product maintenance and development.

---

## PART II — USERS, ORGANISATIONS AND ACCESS MANAGEMENT

### 2. Identity and Account Architecture

This is one of the most important architectural decisions.

AgriFlow must distinguish between an individual person's identity and an organisation's operational environment.

An individual must not need to create a completely separate account every time they interact with another organisation.

#### 2.1 Individual Accounts

Individual accounts represent actual platform participants.

Potential users include:

- Smallholder farmers.
- Commercial farmers.
- Independent agricultural buyers.
- Produce suppliers.
- Procurement agents.
- Aggregation agents.
- Warehouse operators.
- Transporters.
- Drivers.
- Agricultural consultants.
- Independent commodity traders.

An individual account will have:

- Unique user identity.
- Personal profile.
- Contact information.
- Authentication credentials.
- Account verification status.
- Notification preferences.
- Marketplace participation history.
- Relevant commercial activity.
- Organisation memberships, where applicable.

Individual accounts should have access to basic platform functionality without requiring an organisational subscription.

#### 2.2 Organisation Accounts

Organisations represent commercial or institutional entities operating on the platform.

Examples:

- Agricultural cooperatives.
- Commodity trading companies.
- Agro-processors.
- Exporters.
- Warehouses.
- Transport companies.
- NGOs.
- Agricultural development programmes.
- Commercial farms.
- Agricultural input businesses.

An organisation will have:

- Unique organisation identity.
- Registered or trading name.
- Organisation type.
- Registration information where applicable.
- Physical and operating locations.
- Contact details.
- Verification status.
- Organisation administrators.
- Members and employees.
- Subscription information.
- Activated modules.
- Operational settings.
- Commercial records.
- Audit history.

#### 2.3 Multiple Organisation Memberships

A user may belong to multiple organisations.

For example:

A procurement officer may work for one commodity trader while also participating in an agricultural cooperative.

The same identity should be used for both relationships.

Each organisation must maintain its own:

- Membership records.
- Roles.
- Permissions.
- Operational data.
- Subscription entitlements.
- Audit history.

A user's permissions in one organisation must never automatically grant permissions in another.

#### 2.4 Organisation Roles

The platform should support configurable role-based access.

Initial predefined roles:

| Role | Responsibilities |
|---|---|
| Organisation Owner | Full organisational ownership and control |
| Administrator | Organisation configuration and management |
| Manager | Operational oversight |
| Procurement Officer | Procurement and supplier management |
| Field Agent | Farmer registration and field collection |
| Warehouse Officer | Receiving and inventory operations |
| Finance Officer | Financial records and reconciliation |
| Logistics Officer | Transport and delivery |
| Analyst | Reports and read-only analytics |
| General Member | Assigned limited access |

Organisations must be able to create custom roles and assign permissions where appropriate.

The system must distinguish between:

- Platform administrators.
- Organisation administrators.
- Individual users.
- Organisation employees.
- External operational participants.

#### 2.5 Account Verification

Implement progressive verification.

Verification levels may include:

- Unverified individual.
- Verified individual.
- Verified farmer or supplier.
- Verified buyer.
- Verified transporter.
- Registered organisation.
- Verified organisation.

Verification requirements should depend on the activity being performed.

For example, viewing a public marketplace listing should not require the same verification as publishing a commercial procurement requirement or receiving payments through an integrated payment provider.

Verification must not become a barrier to basic participation.

---

## PART III — SYSTEM ARCHITECTURE

### 3. Architectural Approach

#### 3.1 Primary Architecture

AgriFlow will use a:

**Modular Monolith + Multi-Tenant SaaS + API-First Architecture.**

The platform will initially be deployed as a centralised application with clearly separated business modules.

Each module will have its own domain responsibilities, data ownership boundaries, business rules, services and APIs.

Modules will communicate through explicitly defined internal interfaces and domain events.

This approach provides:

- Lower infrastructure costs.
- Simpler development and deployment.
- Easier debugging.
- Centralised security management.
- Consistent data management.
- A straightforward path to future service extraction.

Microservices must not be introduced simply because they are considered modern architecture.

They should only be considered when demonstrated operational or scaling requirements justify the additional complexity.

#### 3.2 High-Level Architecture

The logical system architecture is:

**User Access Layer**

- Web application.
- Responsive dashboards.
- Progressive Web Application.
- Field operations interface.
- Future mobile applications.
- External API clients.
- Future SMS/USSD channels.

↓

**Application Layer**

- Authentication.
- Individual account management.
- Organisation management.
- Subscription management.
- Module management.
- Marketplace.
- Procurement.
- Aggregation.
- Warehousing.
- Logistics.
- Finance.
- Intelligence.
- Integrations.

↓

**Shared Platform Services**

- Authorization.
- Tenant context.
- Audit logging.
- Notifications.
- File management.
- Background processing.
- Workflow coordination.
- Configuration.
- Reporting infrastructure.

↓

**Data and Infrastructure Layer**

- PostgreSQL.
- Redis.
- Object storage.
- Search infrastructure when justified.
- Application containers.
- Monitoring and logging.
- Backup and recovery systems.

#### 3.3 Technology Stack

The initial technology choices are:

| Component | Technology | Purpose |
|---|---|---|
| Frontend | Next.js | Web application |
| Frontend language | TypeScript | Type safety |
| UI | React | Interface components |
| Styling | Tailwind CSS | Consistent responsive design |
| Backend | Python | Application logic |
| Backend framework | Django | Core application |
| API framework | Django REST Framework | REST APIs |
| Database | PostgreSQL | Primary persistent storage |
| Tenant security | PostgreSQL RLS | Database-level isolation |
| Cache | Redis | Caching and background coordination |
| Background jobs | Celery | Asynchronous tasks |
| API documentation | OpenAPI | API contracts |
| File storage | S3-compatible storage | Documents and attachments |
| Containers | Docker | Reproducible deployment |
| CI/CD | GitHub Actions | Automated validation and releases |
| Reverse proxy | Caddy or Nginx | Routing and TLS |
| Monitoring | OpenTelemetry-compatible tooling | Observability |

Versions must be selected and pinned during repository establishment based on compatibility and supported releases.

Avoid unnecessary dependencies.

#### 3.4 Frontend Architecture

The frontend must be modular and maintainable.

Recommended organisation:

- Authentication and account interfaces.
- Individual user dashboard.
- Organisation dashboard.
- Marketplace interfaces.
- Procurement interfaces.
- Aggregation interfaces.
- Warehouse interfaces.
- Logistics interfaces.
- Finance interfaces.
- Reporting interfaces.
- Platform administration.

The interface must adapt to the user's account context and permissions.

For example, a farmer should not see a complicated enterprise procurement dashboard.

An organisation administrator should see organisation management and operational capabilities relevant to their subscription.

A user belonging to several organisations should be able to switch between authorised organisation workspaces.

The interface should provide:

- Responsive layouts.
- Consistent navigation.
- Accessible controls.
- Search and filtering.
- Clear operational statuses.
- Useful dashboards.
- Meaningful validation messages.
- Empty states.
- Error handling.
- Loading indicators.
- Confirmation for sensitive actions.

The design should be professional, modern, clean and commercially credible.

Avoid unnecessary visual complexity.

#### 3.5 Backend Architecture

The backend must separate business domains.

Each module should contain its own:

- Models.
- Serializers.
- Business services.
- API views or controllers.
- Permissions.
- Validation rules.
- Domain events.
- Tests.

Shared functionality must be implemented in appropriate platform services rather than duplicated across modules.

The backend must not become a collection of tightly coupled views containing all business logic.

Business rules should reside in explicit service layers.

#### 3.6 Database Architecture

PostgreSQL will be the authoritative transactional database.

Use relational modelling and explicit foreign-key relationships.

Requirements:

- UUID-based identifiers where appropriate.
- Database constraints.
- Appropriate indexes.
- Referential integrity.
- Transaction management.
- Migration discipline.
- Tenant-aware queries.
- Auditable records.
- Appropriate deletion policies.

Avoid using JSON fields as a replacement for proper relational modelling.

JSON fields may be used for genuinely flexible configuration or external payloads.

#### 3.7 Tenant Isolation

Multi-tenancy is mandatory from the beginning.

The initial model will be a shared PostgreSQL database with shared application infrastructure and logically isolated organisational data.

Tenant-owned records must carry explicit ownership context.

PostgreSQL Row-Level Security must provide an additional database security boundary.

Requirements:

1. Every tenant-owned operation must establish a verified organisation context.
2. The backend must validate organisation membership.
3. Tenant context must be applied within the database transaction.
4. Database connection pooling must not allow tenant context to leak between requests.
5. Background jobs must explicitly establish their tenant context.
6. API endpoints must enforce tenant authorization.
7. Cross-tenant queries must be prohibited unless an explicitly authorised platform-level operation requires them.
8. Tests must attempt unauthorised cross-tenant access.
9. Administrative support access must be restricted and audited.
10. Public marketplace information must have explicit publication and visibility rules.

Do not assume that filtering records by organisation in frontend code is sufficient.

Database and application controls must work together.

Individual identities are global. Organisation-owned business records are tenant-scoped.

Public marketplace listings are selectively visible according to their publication status, not because tenant isolation has been disabled.

---

## PART IV — MODULAR PLATFORM DESIGN

### 4. Core Platform Services

The core platform is mandatory and cannot be disabled by customers.

#### 4.1 Identity and Authentication

Responsibilities:

- Registration.
- Login and logout.
- Password management.
- Email and phone verification.
- Session management.
- Account recovery.
- Multi-factor authentication where appropriate.
- Account suspension.
- Authentication auditing.

Use secure authentication practices and short-lived access credentials where applicable.

#### 4.2 Organisation Management

Responsibilities:

- Organisation creation.
- Organisation verification.
- Membership management.
- Invitations.
- Role assignment.
- Permission management.
- Organisation switching.
- Organisation settings.
- Organisation suspension and closure.

#### 4.3 Subscription and Billing Management

Responsibilities:

- Subscription plans.
- Module entitlements.
- Billing periods.
- Subscription status.
- Usage limits.
- Invoices.
- Payment status.
- Renewals.
- Grace periods.
- Plan changes.
- Suspension and reactivation.

Entitlements must be enforced by the backend.

Hiding an interface element must never be treated as subscription enforcement.

#### 4.4 Module Management

Organisations must be able to activate and configure supported modules.

The platform must understand:

- Available modules.
- Module dependencies.
- Module availability by plan.
- Module activation.
- Module suspension.
- Module-specific configuration.
- Module usage.
- Module billing.

A module must not be activated when required dependencies or permissions are missing.

Module deactivation must not automatically delete historical data.

Where modules depend on each other, their relationships must be explicitly documented.

#### 4.5 Notifications

Support:

- In-app notifications.
- Email notifications.
- SMS notifications through supported providers.
- Operational alerts.
- Procurement notifications.
- Delivery updates.
- Payment status updates.
- Subscription notifications.

Notifications should be configurable by users and organisations.

#### 4.6 Audit Logging

Record significant activities:

- Authentication events.
- Organisation membership changes.
- Permission changes.
- Module activation.
- Procurement creation and approval.
- Weight and grading corrections.
- Stock movements.
- Dispatch and delivery.
- Financial adjustments.
- Payment reconciliation.
- Administrative interventions.

Audit records should capture:

- Actor.
- Action.
- Target record.
- Organisation context.
- Timestamp.
- Relevant before-and-after values where appropriate.
- Reason for sensitive changes.
- Request or correlation identifier.

Audit records must not be casually editable or deleted by ordinary users.

#### 4.7 Platform Administration

UTS must have a separate platform administration environment.

Capabilities:

- User management.
- Organisation management.
- Verification administration.
- Subscription oversight.
- Module catalogue management.
- System configuration.
- Operational monitoring.
- Customer support.
- Audit review.
- Usage reporting.
- Platform health.

Platform administrators must not automatically have unrestricted access to customer business data.

Sensitive support access must be controlled, justified and audited.

---

## PART V — BUSINESS MODULE SPECIFICATIONS

### 5. Marketplace Module

**Purpose:** Connect agricultural producers and commercial buyers.

The marketplace should support individual users and organisations.

#### 5.1 Supplier Listings

Users should be able to advertise available produce.

A listing should support:

- Commodity.
- Variety where applicable.
- Available quantity.
- Unit of measurement.
- Location.
- Expected availability.
- Harvest or production period where relevant.
- Asking price or negotiable pricing.
- Quality information.
- Images.
- Supplier identity.
- Verification status.
- Listing status.

Listings should have lifecycle states such as:

Draft → Published → Reserved → Completed → Closed.

Additional states may include Expired and Suspended.

#### 5.2 Buyer Requirements

Buyers should be able to publish purchase requirements.

A requirement should include:

- Commodity.
- Required quantity.
- Minimum and maximum acceptable quality.
- Delivery location.
- Required delivery period.
- Target or negotiated price.
- Purchasing terms.
- Payment conditions.
- Buyer verification.
- Requirement status.

#### 5.3 Offers and Negotiations

Support:

- Buyer enquiries.
- Supplier responses.
- Purchase offers.
- Counteroffers.
- Negotiation history.
- Offer acceptance.
- Offer expiry.
- Rejection.
- Withdrawal.

Important commercial communications should remain traceable.

#### 5.4 Marketplace Transactions

Accepted offers should be capable of generating structured commercial records.

The marketplace should connect to procurement, delivery and finance when the relevant modules are activated.

The platform must distinguish between:

- An enquiry.
- An offer.
- An accepted agreement.
- A purchase order.
- A completed delivery.
- A financial settlement.

These are different business events.

#### 5.5 Marketplace Trust

Introduce:

- Verified profiles.
- Transaction histories.
- Supplier performance records.
- Buyer performance records.
- Complaint handling.
- Dispute records.
- Listing moderation.

Reputation mechanisms should be based on verifiable activity rather than unsubstantiated public ratings.

---

### 6. Farmer and Supplier Management Module

**Purpose:** Maintain structured agricultural supplier and farmer records.

Capabilities:

- Individual farmer profiles.
- Commercial supplier profiles.
- Farmer group registration.
- Cooperative membership.
- Contact information.
- Location information.
- Agricultural production information.
- Commodity specialisation.
- Production seasons.
- Expected availability.
- Historical supply.
- Supplier verification.
- Relationship management.

Organisations should be able to maintain private supplier records without publishing them to the marketplace.

A farmer should not need to be registered separately for every organisation.

Where a farmer participates in several programmes or supply arrangements, the platform should maintain distinct organisational relationships while preserving a single individual identity.

Farmer information must be collected only where necessary and handled according to applicable privacy requirements.

AgriFlow should not attempt to replace national farmer registration systems such as NAMIS.

Where legally and technically feasible, future integrations may support verified external identifiers.

---

### 7. Procurement Management Module

**Purpose:** Digitise commercial agricultural purchasing.

This is a priority business module because procurement is a strong potential entry point for paying customers.

#### 7.1 Procurement Campaigns

Organisations should be able to create procurement campaigns.

A campaign should contain:

- Campaign name.
- Organisation.
- Commodity.
- Target quantity.
- Procurement period.
- Quality requirements.
- Purchase price or pricing rules.
- Collection locations.
- Supplier eligibility.
- Assigned agents.
- Procurement budget.
- Campaign status.

Example:

**Soybean Procurement Campaign**

- Target: 100 MT.
- Collection centres: 3.
- Participating farmers: Multiple.
- Procurement period: Configurable.
- Target completion: 100 MT.

#### 7.2 Procurement Operations

Capabilities:

- Purchase requests.
- Purchase orders.
- Supplier selection.
- Procurement assignments.
- Supplier quotations.
- Purchase approvals.
- Purchase receipts.
- Procurement tracking.
- Outstanding quantities.
- Procurement expenditure.
- Supplier payment obligations.

#### 7.3 Procurement Agent Management

Agents should receive assigned tasks and operational responsibilities.

The system should record:

- Assigned campaign.
- Assigned collection location.
- Farmer or supplier interactions.
- Expected quantities.
- Actual quantities.
- Purchases.
- Pending records.
- Agent performance.

#### 7.4 Procurement Approvals

Configurable approval workflows should support:

- Purchase request approval.
- Price approval.
- Procurement budget approval.
- Purchase order approval.
- Exception approval.

Approval thresholds should be configurable by organisation.

#### 7.5 Procurement Performance

Management should see:

- Target versus actual procurement.
- Quantity purchased.
- Procurement expenditure.
- Average purchase price.
- Supplier contribution.
- Agent performance.
- Collection-centre performance.
- Remaining procurement requirements.

---

### 8. Aggregation and Collection Management Module

**Purpose:** Manage the physical collection and aggregation of agricultural produce.

This module connects individual farmer deliveries with larger commercial lots.

#### 8.1 Collection Centres

Support:

- Multiple collection centres.
- Centre locations.
- Capacity.
- Operating schedules.
- Assigned personnel.
- Equipment records.
- Operational status.

#### 8.2 Produce Receiving

Every delivery should create a receiving record.

Capture:

- Supplier or farmer.
- Procurement campaign.
- Collection centre.
- Commodity.
- Delivery date.
- Quantity received.
- Measurement unit.
- Gross weight.
- Tare weight.
- Net weight.
- Deductions.
- Quality assessment.
- Accepted quantity.
- Rejected quantity.
- Receiving officer.

#### 8.3 Weighing

Support manual weighing and future integrations with digital weighing equipment.

The system must distinguish:

- Gross weight.
- Tare weight.
- Net weight.
- Approved deductions.
- Final accepted quantity.

All weight corrections must be traceable.

#### 8.4 Grading and Quality Control

Quality requirements must be configurable by commodity and purchasing agreement.

Potential quality attributes:

- Moisture content.
- Foreign matter.
- Damaged produce.
- Discolouration.
- Impurities.
- Grade classification.
- Other commodity-specific measurements.

Do not hardcode one grading standard for every commodity.

#### 8.5 Aggregation Lots

Produce received from several suppliers may be combined into a commercial lot.

The system must preserve the relationship between:

- Original farmer deliveries.
- Collection records.
- Accepted quantities.
- Aggregation lots.
- Warehouse batches.
- Subsequent transfers.
- Final dispatches.

This is essential for traceability.

#### 8.6 Collection Reconciliation

Management should be able to compare:

- Expected quantity.
- Delivered quantity.
- Accepted quantity.
- Rejected quantity.
- Outstanding quantity.
- Supplier payment obligations.

---

### 9. Warehousing and Inventory Module

**Purpose:** Manage agricultural produce after collection and throughout storage.

#### 9.1 Warehouse Management

Support:

- Multiple warehouses.
- Warehouse locations.
- Storage zones.
- Capacity.
- Commodity restrictions.
- Warehouse personnel.
- Storage conditions where recorded.
- Warehouse availability.

#### 9.2 Goods Receiving

Goods received into a warehouse should generate a Goods Received Note (GRN).

Records should include:

- Supplier or originating collection centre.
- Related procurement.
- Related aggregation lot.
- Commodity.
- Quantity.
- Quality grade.
- Batch reference.
- Receiving date.
- Warehouse location.
- Receiving officer.

#### 9.3 Inventory Management

Capabilities:

- Available stock.
- Reserved stock.
- Stock in transit.
- Damaged stock.
- Rejected stock.
- Stock on hold.
- Stock dispatched.
- Stock adjustments.

Use a movement-based inventory model.

Stock changes should be recorded as transactions rather than achieved through arbitrary manual balance editing.

#### 9.4 Stock Transfers

Support transfers between:

- Warehouse zones.
- Warehouses.
- Collection centres.
- External destinations.

Transfers should maintain origin and destination records.

#### 9.5 Losses and Adjustments

Record:

- Moisture-related losses.
- Spoilage.
- Physical damage.
- Theft or unexplained shortages.
- Quality downgrades.
- Approved inventory adjustments.

Sensitive adjustments require authorisation and audit history.

#### 9.6 Stock Valuation

Where the finance module is activated, support configurable valuation methods.

The initial accounting design should consider weighted average costing for agricultural inventory, while keeping the valuation policy configurable.

#### 9.7 Inventory Reporting

Provide:

- Stock on hand.
- Stock by commodity.
- Stock by warehouse.
- Stock by grade.
- Stock ageing.
- Stock movement.
- Stock losses.
- Inventory valuation.
- Available storage capacity.

---

### 10. Logistics and Delivery Module

**Purpose:** Coordinate the movement of produce between collection centres, warehouses, buyers and processing facilities.

#### 10.1 Transporter Management

Maintain:

- Transporter profiles.
- Company information.
- Contact details.
- Vehicle information.
- Driver records.
- Vehicle capacity.
- Service areas.
- Verification status.

#### 10.2 Transport Requests

Organisations should be able to request transportation services.

Capture:

- Origin.
- Destination.
- Commodity.
- Quantity.
- Load requirements.
- Collection date.
- Delivery deadline.
- Transport instructions.
- Expected transport cost.

#### 10.3 Assignment Management

Support:

- Transporter selection.
- Quotations.
- Assignment.
- Vehicle allocation.
- Driver allocation.
- Dispatch preparation.

#### 10.4 Consignment Management

A consignment should track:

- Consignment reference.
- Related procurement.
- Related warehouse dispatch.
- Commodity.
- Quantity.
- Vehicle.
- Driver.
- Origin.
- Destination.
- Dispatch date.
- Expected arrival.
- Actual arrival.
- Delivery status.

#### 10.5 Proof of Delivery

Capture:

- Receiving organisation.
- Receiving officer.
- Delivered quantity.
- Accepted quantity.
- Rejected quantity.
- Delivery timestamp.
- Supporting documents.
- Digital acknowledgement where supported.

#### 10.6 Logistics Reconciliation

Compare:

- Quantity dispatched.
- Quantity delivered.
- Quantity accepted.
- Quantity rejected.
- Transport costs.
- Outstanding delivery obligations.

Future capabilities may include GPS tracking and external fleet-management integrations.

Real-time tracking must not be promised until a reliable integration is available.

---

### 11. Finance and Financial Reconciliation Module

**Purpose:** Maintain accurate commercial financial records associated with agricultural transactions.

This module must be treated as a serious financial control system, not simply a collection of payment fields.

#### 11.1 Financial Scope

Support:

- Supplier payables.
- Buyer receivables.
- Purchase obligations.
- Sales invoices.
- Payment registers.
- Payment allocations.
- Transaction expenses.
- Transport expenses.
- Handling costs.
- Storage costs.
- Commissions.
- Financial adjustments.
- Reconciliation reports.

#### 11.2 Farmer Payments

For each supplier, the platform should maintain:

- Accepted quantity.
- Agreed unit price.
- Gross purchase value.
- Deductions.
- Approved adjustments.
- Net amount payable.
- Amount paid.
- Outstanding balance.
- Payment status.

#### 11.3 Buyer Invoicing

Support:

- Sales invoices.
- Invoice items.
- Delivery references.
- Due dates.
- Payment terms.
- Partial payments.
- Outstanding balances.
- Credit notes and adjustments where appropriate.

#### 11.4 Payment Recording

Initially, AgriFlow should record payments made through external channels.

Possible channels:

- Bank transfers.
- Airtel Money.
- TNM Mpamba.
- Cash.
- Other supported payment methods.

Payment provider integrations must be implemented only after technical and commercial validation.

The platform should distinguish between a manually recorded payment and a provider-confirmed payment.

#### 11.5 Reconciliation

Reconciliation should connect:

- Procurement records.
- Supplier obligations.
- Purchase invoices.
- Payment records.
- Buyer invoices.
- Delivery confirmations.
- Bank or mobile money references.

#### 11.6 Financial Integrity

Important requirements:

- Financial records must be traceable.
- Completed transactions must not be silently overwritten.
- Corrections must create auditable adjustments.
- Payment allocations must be explicit.
- Duplicate payment references must be detected where possible.
- Financial reports must reconcile to underlying transactions.
- Access must be restricted by financial permissions.

The initial product is not a replacement for a fully fledged statutory accounting package.

AgriFlow should provide operational financial management and support exports or integrations with accounting systems.

#### 11.7 Profitability Analysis

Calculate profitability by:

- Commodity.
- Procurement campaign.
- Buyer.
- Supplier.
- Warehouse.
- Transaction.
- Organisation.

Potential cost components:

- Purchase cost.
- Transport.
- Handling.
- Storage.
- Inspection.
- Processing.
- Commissions.
- Other operational expenses.

Revenue and cost calculations must be transparent and reproducible.

---

### 12. Intelligence and Reporting Module

**Purpose:** Convert operational records into useful business intelligence.

#### 12.1 Operational Dashboards

Provide role-specific dashboards.

Examples:

**Organisation Owner**

- Overall business activity.
- Procurement performance.
- Inventory position.
- Sales and outstanding balances.
- Operational profitability.

**Procurement Manager**

- Active campaigns.
- Procurement progress.
- Supplier performance.
- Collection centre performance.
- Procurement expenditure.

**Warehouse Manager**

- Available stock.
- Incoming deliveries.
- Outgoing dispatches.
- Warehouse capacity.
- Inventory losses.

**Finance Officer**

- Outstanding payables.
- Outstanding receivables.
- Payments.
- Reconciliation status.
- Financial exceptions.

#### 12.2 Reporting

Support:

- Daily reports.
- Weekly reports.
- Monthly reports.
- Campaign reports.
- Supplier reports.
- Commodity reports.
- Inventory reports.
- Delivery reports.
- Financial reports.

Exports should include CSV and Excel where appropriate, with PDF reports for formal business documentation.

#### 12.3 Agricultural Programme Reporting

This is an important potential institutional use case.

Support programme-level reporting:

- Registered participants.
- Participating farmer groups.
- Farmers engaged.
- Procurement volumes.
- Commodities collected.
- Farmer participation by location.
- Produce delivered.
- Payment status.
- Programme performance.

Reports must distinguish between verified transactions and self-reported programme information.

#### 12.4 Advanced Analytics

Future capabilities may include:

- Commodity price trends.
- Supply forecasting.
- Procurement forecasting.
- Seasonal analysis.
- Supplier performance scoring.
- Inventory forecasting.
- Delivery performance.
- Demand analysis.

AI should be introduced only when sufficient reliable data and a clear business case exist.

---

## PART VI — CROSS-CUTTING PLATFORM CAPABILITIES

### 13. Commodity and Measurement Management

AgriFlow must support multiple agricultural commodities without requiring separate implementations for each crop.

Create a configurable commodity catalogue.

Each commodity may define:

- Name.
- Category.
- Description.
- Common varieties.
- Standard units.
- Permitted grades.
- Quality attributes.
- Measurement rules.
- Storage considerations.
- Commodity-specific settings.

#### 13.1 Measurement Units

Support common units such as:

- Kilograms.
- Metric tonnes.
- Grams.
- Litres where applicable.
- Bags.
- Crates.
- Other configurable units.

Conversion rules must be explicit.

For example, a bag must not automatically be treated as a fixed number of kilograms unless the relevant commodity and agreement define that conversion.

Store canonical measurements where appropriate, while preserving the original recorded unit and quantity.

#### 13.2 Currency

The initial market will primarily use Malawi Kwacha (MWK).

The system should nevertheless support multi-currency architecture for future regional expansion.

Exchange rates and currency conversions must be recorded explicitly.

---

### 14. Offline Operations and Synchronisation

Offline capability is a core requirement, particularly for rural collection centres.

#### 14.1 Initial Offline Strategy

Use a Progressive Web Application with local data storage and a controlled synchronisation mechanism.

The application should support selected field operations when connectivity is unavailable.

Priority offline activities:

- Viewing previously downloaded assignments.
- Viewing authorised supplier information.
- Recording deliveries.
- Capturing weights.
- Recording grading.
- Capturing supporting photographs.
- Saving draft transactions.
- Queuing submissions.

#### 14.2 Synchronisation

When connectivity returns:

1. Identify pending submissions.
2. Validate the local record.
3. Submit it to the server.
4. Apply idempotency controls.
5. Validate permissions and current business state.
6. Accept or reject the operation.
7. Return a synchronisation result.
8. Update the local record.
9. Flag conflicts for resolution.

#### 14.3 Conflict Management

Never silently overwrite conflicting commercial records.

Examples:

- A procurement campaign was closed while an agent was offline.
- Stock was transferred while another user recorded a delivery.
- A supplier quantity was corrected centrally.
- A purchase order was cancelled before an offline submission arrived.

The platform must provide explicit conflict handling.

The server remains authoritative for final commercial state.

#### 14.4 Offline Limitations

Do not promise that every platform function will operate offline.

Authentication changes, payment confirmation, approvals, subscription management and other sensitive operations may require connectivity.

The application must clearly communicate which operations are available offline.

---

### 15. Search and Discovery

Search is important across both individual and organisational environments.

Initial search capabilities:

- Commodity search.
- Farmer and supplier search.
- Buyer search.
- Listing search.
- Organisation search.
- Procurement campaign search.
- Warehouse search.
- Transaction reference search.

Search results must respect permissions and publication visibility.

Start with PostgreSQL search capabilities.

Introduce specialised search infrastructure only when actual scale or performance requirements justify it.

---

### 16. Integration Architecture

AgriFlow must be API-first.

External systems should integrate through controlled and documented interfaces.

Potential integrations:

| Integration | Purpose |
|---|---|
| Airtel Money | Payment status and reconciliation |
| TNM Mpamba | Payment status and reconciliation |
| Banks | Payment references and statements |
| SMS providers | Notifications and verification |
| Email providers | Transactional notifications |
| Accounting software | Financial exports and integrations |
| Weighing equipment | Automated weight capture |
| External logistics systems | Delivery and fleet information |
| Government systems | Authorised agricultural data exchange |
| Identity services | External verification where available |

Integration requirements:

- Authentication.
- Authorization.
- API versioning.
- Request validation.
- Idempotency.
- Rate limiting.
- Error handling.
- Logging.
- Retry management.
- Integration monitoring.

Never assume an external provider has a public API or that integration access is commercially available.

Validate each provider before implementation.

---

## PART VII — COMMERCIAL MODEL AND PRICING

### 17. Revenue Architecture

AgriFlow should use a hybrid commercial model.

UTS earns revenue from software access while potentially earning additional revenue from facilitated agricultural transactions and related services.

#### 17.1 Individual Plans

**Individual Free**

Intended for basic platform participation.

Potential capabilities:

- Individual profile.
- Basic marketplace access.
- Produce listings within reasonable limits.
- Buyer enquiries.
- Basic transaction history.
- Participation in organisational activities.

**Individual Pro**

Potential capabilities:

- Enhanced listings.
- Additional commercial tools.
- Advanced supplier profile.
- Expanded history and reporting.
- Premium notifications.
- Additional marketplace features.

Free participation should remain attractive enough to encourage marketplace growth.

#### 17.2 Organisation Plans

**Organisation Starter**

For small agricultural businesses and cooperatives.

Potential features:

- Organisation workspace.
- Basic membership management.
- Selected modules.
- Basic reports.
- Limited users.
- Standard support.

**Organisation Professional**

For growing businesses.

Potential features:

- Expanded module selection.
- Additional users.
- Advanced procurement.
- Inventory management.
- Financial reconciliation.
- Advanced reporting.
- Higher operational limits.

**Enterprise**

For large businesses and institutions.

Potential features:

- Custom module combinations.
- Advanced permissions.
- Multiple operational locations.
- Custom integrations.
- Dedicated support.
- Advanced reporting.
- Higher usage limits.
- Optional dedicated deployment.

#### 17.3 Transaction-Based Revenue

Potential transaction revenue:

- Marketplace transaction commission.
- Buyer-side transaction fees.
- Seller-side transaction fees where commercially acceptable.
- Procurement coordination fees.
- Logistics coordination fees.
- Premium verification services where justified.

Avoid charging multiple fees for the same transaction without clear commercial justification.

#### 17.4 Additional Revenue

- Implementation fees.
- Onboarding.
- Training.
- Custom integrations.
- Data migration.
- Enterprise support.
- Premium analytics.
- SMS bundles.
- Custom deployments.

#### 17.5 Pricing Principles

Pricing must be researched rather than invented.

Evaluate:

- Customer size.
- Number of users.
- Activated modules.
- Number of locations.
- Transaction volume.
- Storage and infrastructure usage.
- Support requirements.
- Willingness to pay.
- Competitor pricing.
- Customer profitability.

The commercial model should allow small customers to start affordably while giving larger organisations a clear upgrade path.

---

## PART VIII — DATA MODEL AND DOMAIN BOUNDARIES

### 18. Core Data Architecture

The implementation team must produce a detailed entity relationship diagram before major business-module development.

The following is the initial logical domain model.

#### 18.1 Identity Domain

- User.
- UserProfile.
- UserContact.
- UserVerification.
- UserSession.
- Organisation.
- OrganisationProfile.
- OrganisationMembership.
- OrganisationInvitation.
- Role.
- Permission.
- RolePermission.
- MembershipRole.

#### 18.2 Subscription Domain

- SubscriptionPlan.
- Subscription.
- SubscriptionInvoice.
- SubscriptionPayment.
- Module.
- ModuleDependency.
- ModuleEntitlement.
- OrganisationModule.
- UsageRecord.
- BillingEvent.

#### 18.3 Agricultural Domain

- Commodity.
- CommodityCategory.
- CommodityVariety.
- MeasurementUnit.
- UnitConversion.
- CommodityGrade.
- QualityAttribute.
- AgriculturalLocation.
- FarmerProfile.
- SupplierProfile.
- FarmerGroup.
- FarmerGroupMembership.

#### 18.4 Marketplace Domain

- ProduceListing.
- BuyerRequirement.
- Offer.
- CounterOffer.
- MarketplaceConversation.
- MarketplaceTransaction.
- BuyerSupplierRelationship.
- TransactionAgreement.

#### 18.5 Procurement Domain

- ProcurementCampaign.
- ProcurementRequirement.
- PurchaseRequest.
- PurchaseOrder.
- PurchaseOrderItem.
- ProcurementAssignment.
- ProcurementReceipt.
- ProcurementApproval.

#### 18.6 Aggregation Domain

- CollectionCentre.
- CollectionAssignment.
- DeliveryRecord.
- WeighingRecord.
- QualityInspection.
- AggregationLot.
- LotContribution.
- RejectionRecord.

#### 18.7 Warehousing Domain

- Warehouse.
- WarehouseZone.
- WarehouseBatch.
- GoodsReceivedNote.
- InventoryItem.
- InventoryMovement.
- StockReservation.
- StockTransfer.
- StockAdjustment.
- StockLoss.

#### 18.8 Logistics Domain

- Transporter.
- Vehicle.
- Driver.
- TransportRequest.
- TransportQuotation.
- TransportAssignment.
- Consignment.
- DispatchRecord.
- DeliveryConfirmation.
- ProofOfDelivery.

#### 18.9 Finance Domain

- FinancialAccount.
- SupplierPayable.
- CustomerReceivable.
- Invoice.
- InvoiceItem.
- Payment.
- PaymentAllocation.
- Expense.
- FinancialAdjustment.
- ReconciliationRecord.
- TransactionCost.

#### 18.10 Intelligence Domain

Reporting should primarily consume authorised operational data through defined queries, reporting services or future analytical data stores.

Avoid introducing unnecessary duplicated operational databases during initial development.

#### 18.11 Important Data Relationships

The system must preserve the following traceability chain:

**Individual Farmer → Supplier Relationship → Procurement Campaign → Delivery Record → Quality Inspection → Aggregation Lot → Warehouse Batch → Dispatch → Buyer Delivery → Financial Settlement.**

This is one of the most important product capabilities.

A management user should be able to trace a delivered commercial lot back to its original supplier contributions.

---

## PART IX — BUSINESS WORKFLOWS

### 19. Standard Agricultural Transaction Lifecycle

The platform should support the following illustrative workflow.

#### Step 1: Market Opportunity

A buyer publishes a requirement for 100 MT of soybeans.

#### Step 2: Supplier Discovery

The buyer identifies potential suppliers through the marketplace or its private supplier network.

#### Step 3: Commercial Agreement

The buyer and suppliers agree on quantities, quality standards, pricing and delivery conditions.

#### Step 4: Procurement Campaign

The buyer creates a procurement campaign with defined collection locations and targets.

#### Step 5: Supplier Participation

Farmers and cooperatives are linked to the campaign.

#### Step 6: Collection

Produce is delivered to assigned collection centres.

#### Step 7: Inspection

The produce is weighed, graded and accepted or rejected according to the agreed conditions.

#### Step 8: Aggregation

Accepted quantities are combined into traceable commercial lots.

#### Step 9: Warehousing

The produce is received into warehouses and allocated to stock batches.

#### Step 10: Dispatch

The buyer or destination organisation receives a delivery consignment.

#### Step 11: Delivery Confirmation

Delivered and accepted quantities are recorded.

#### Step 12: Financial Reconciliation

Supplier payables, buyer receivables, transport expenses and transaction costs are reconciled.

#### Step 13: Reporting

Management receives operational and financial reports.

Every step must maintain references to relevant previous transactions.

Not every customer will use every step. The workflow must accommodate different combinations of activated modules.

---

## PART X — TECHNICAL SECURITY AND RELIABILITY

### 20. Security Architecture

Security must be designed into the foundation rather than introduced near release.

#### 20.1 Authentication

Implement:

- Secure password hashing.
- Account verification.
- Password reset.
- Session revocation.
- Secure token handling.
- Rate limiting.
- Protection against brute-force attacks.
- Optional MFA.

#### 20.2 Authorization

Implement:

- Role-based access control.
- Organisation-scoped permissions.
- Resource-level authorization.
- Module entitlement checks.
- Platform-level administrative controls.

Every sensitive backend operation must independently verify authorization.

#### 20.3 Data Protection

Requirements:

- HTTPS.
- Secure secrets management.
- Encryption at rest where supported.
- Secure backup storage.
- Restricted database access.
- Sensitive data minimisation.
- Controlled file access.
- Secure document downloads.
- Audit logging.

#### 20.4 Application Security

Protect against:

- SQL injection.
- Cross-site scripting.
- Cross-site request forgery.
- Broken access control.
- Insecure direct object references.
- Insecure file uploads.
- Authentication weaknesses.
- API abuse.
- Tenant boundary violations.

Use recognised OWASP security guidance.

#### 20.5 Financial and Inventory Controls

Critical transactions must use database transactions and appropriate locking or concurrency controls.

Prevent:

- Duplicate purchases.
- Duplicate payment allocations.
- Negative inventory where prohibited.
- Invalid stock transfers.
- Unauthorised financial adjustments.
- Duplicate offline submissions.
- Unauthorised procurement approvals.

#### 20.6 Compliance Research

Before commercial operation, assess applicable requirements relating to:

- Malawi data protection legislation.
- Electronic transactions.
- Consumer protection.
- Taxation and invoicing.
- Payment services.
- Agricultural trading.
- Commodity quality and standards.
- Warehouse receipts where applicable.
- Export documentation where applicable.
- Relevant institutional procurement requirements.

The platform must not advertise regulated financial, payment or warehouse receipt services without establishing the necessary legal and commercial arrangements.

---

## PART XI — DEVELOPMENT AND REPOSITORY GOVERNANCE

### 21. Repository Establishment

The repository must be created as a professional UTS engineering project.

The final GitHub repository name should be:

**UTS-AgriFlow**

The repository should contain:

- Backend application.
- Frontend application.
- Documentation.
- Automated tests.
- Development environment.
- Container configuration.
- CI/CD workflows.
- Deployment configuration.
- Operational scripts.

#### 21.1 Proposed Repository Structure

```text
UTS-AgriFlow/
│
├── apps/
│   ├── backend/
│   │   ├── config/
│   │   ├── core/
│   │   ├── identity/
│   │   ├── organizations/
│   │   ├── subscriptions/
│   │   ├── commodities/
│   │   ├── suppliers/
│   │   ├── marketplace/
│   │   ├── procurement/
│   │   ├── aggregation/
│   │   ├── warehousing/
│   │   ├── logistics/
│   │   ├── finance/
│   │   ├── intelligence/
│   │   └── integrations/
│   │
│   └── frontend/
│       ├── app/
│       ├── components/
│       ├── features/
│       ├── hooks/
│       ├── lib/
│       ├── services/
│       ├── types/
│       └── public/
│
├── infrastructure/
│   ├── docker/
│   ├── deployment/
│   ├── monitoring/
│   └── scripts/
│
├── docs/
│   ├── product/
│   ├── architecture/
│   ├── adr/
│   ├── database/
│   ├── api/
│   ├── security/
│   ├── development/
│   ├── testing/
│   ├── deployment/
│   └── operations/
│
├── tests/
│   ├── integration/
│   ├── security/
│   └── end-to-end/
│
├── .github/
│   └── workflows/
│
├── docker-compose.yml
├── .env.example
├── .gitignore
├── AGENTS.md
├── README.md
└── LICENSE
```

This is a proposed logical structure. The implementation team may refine it during repository establishment, provided the approved architectural boundaries remain intact.

#### 21.2 Documentation Requirements

The repository must maintain:

**README.md**

- Product overview.
- Features.
- Technology stack.
- Local setup.
- Development instructions.
- Testing.
- Deployment overview.

**AGENTS.md**

- Project-specific coding instructions.
- Architecture rules.
- Security requirements.
- Development workflow.
- Testing requirements.
- Documentation requirements.
- Prohibited implementation shortcuts.

**Architecture documentation**

- System architecture.
- Domain boundaries.
- Data architecture.
- Multi-tenancy.
- Module dependencies.
- Integration strategy.
- Deployment topology.

**Architecture Decision Records**

Every significant architectural decision should have an ADR containing:

- Context.
- Problem.
- Options considered.
- Decision.
- Consequences.
- Status.

Never silently change an approved architectural decision.

---

## PART XII — DEVELOPMENT ROADMAP

### 22. Development Phases

Development should proceed in controlled releases.

The phases below define the intended delivery sequence, not an instruction to develop every capability simultaneously.

Each phase requires planning, implementation, testing, review and acceptance.

#### PHASE 0 — Product Discovery and Engineering Foundation

**Objective:** Establish the product's technical and commercial foundations.

Deliverables:

1. Final product requirements document.
2. Initial market research.
3. Competitor analysis.
4. Customer personas.
5. Commercial use cases.
6. User journeys.
7. Domain model.
8. Entity relationship diagram.
9. Architecture decision records.
10. Repository structure.
11. Development environment.
12. CI/CD foundation.
13. Security baseline.
14. Initial UI design system.

Acceptance criteria:

- Product scope is documented.
- Architecture is consistent.
- Domain boundaries are defined.
- Repository setup is reproducible.
- CI checks operate successfully.
- Initial development documentation is complete.

No premature full-module implementation.

#### PHASE 1 — Platform Foundation

**Objective:** Build the identity and organisational foundation.

Deliverables:

- Individual registration.
- Authentication.
- Individual profiles.
- Organisation registration.
- Organisation profiles.
- Organisation membership.
- Multiple organisation membership.
- Role-based permissions.
- Organisation switching.
- Verification framework.
- Tenant context.
- Database Row-Level Security.
- Audit logging.
- Platform administration foundation.

Acceptance criteria:

- Individuals can register and authenticate.
- Organisations can be created.
- Users can join multiple organisations.
- Roles are enforced.
- Tenant isolation is verified through automated tests.
- Unauthorised access is rejected.
- Sensitive changes are audited.

This phase is a prerequisite for all tenant-owned business modules.

#### PHASE 2 — Commercial Platform and Module Management

**Objective:** Establish the configurable SaaS business model.

Deliverables:

- Module catalogue.
- Module dependencies.
- Subscription plans.
- Subscription lifecycle.
- Module activation.
- Module deactivation.
- Entitlement enforcement.
- Usage tracking.
- Billing records.
- Organisation subscription administration.
- Platform subscription administration.

Acceptance criteria:

- Organisations can select permitted modules.
- Module dependencies are enforced.
- Backend entitlement checks operate.
- Subscription states are managed correctly.
- Deactivation does not destroy historical business records.

#### PHASE 3 — Agricultural Foundation

**Objective:** Build the reusable agricultural data infrastructure.

Deliverables:

- Commodity catalogue.
- Commodity categories.
- Varieties.
- Measurement units.
- Unit conversions.
- Quality attributes.
- Agricultural locations.
- Farmer records.
- Supplier records.
- Farmer groups.
- Supplier relationships.
- Basic agricultural dashboards.

Acceptance criteria:

- Multiple commodities are supported.
- Measurement rules are explicit.
- Individual and organisational supplier relationships work.
- Supplier data is appropriately protected.
- Data is reusable across modules.

#### PHASE 4 — Marketplace

**Objective:** Enable agricultural participants to discover commercial opportunities.

Deliverables:

- Produce listings.
- Buyer requirements.
- Search.
- Offers.
- Counteroffers.
- Negotiation history.
- Listing moderation.
- Marketplace verification.
- Accepted commercial agreements.
- Marketplace dashboards.

Acceptance criteria:

- Individuals and organisations can participate.
- Buyers can publish requirements.
- Suppliers can advertise produce.
- Offers and agreements are traceable.
- Private organisational supplier records remain private.
- Marketplace visibility rules are enforced.

#### PHASE 5 — Procurement and Aggregation

**Objective:** Enable commercial purchasing and collection operations.

Deliverables:

- Procurement campaigns.
- Procurement requirements.
- Purchase orders.
- Procurement assignments.
- Procurement approvals.
- Collection centres.
- Delivery records.
- Weighing.
- Quality inspection.
- Aggregation lots.
- Supplier contributions.
- Collection reconciliation.

Acceptance criteria:

- Buyers can create procurement campaigns.
- Agents can receive assignments.
- Farmer deliveries are recorded.
- Weights and quality assessments are traceable.
- Aggregated quantities reconcile with original supplier contributions.
- Procurement progress reports are accurate.

#### PHASE 6 — Warehousing and Traceability

**Objective:** Manage agricultural stock from receiving to dispatch.

Deliverables:

- Warehouse management.
- Warehouse zones.
- Goods Received Notes.
- Warehouse batches.
- Inventory movements.
- Stock reservations.
- Stock transfers.
- Stock adjustments.
- Stock losses.
- Inventory reporting.
- Traceability.

Acceptance criteria:

- Stock movements are auditable.
- Quantities reconcile.
- Duplicate movements are prevented.
- Batch provenance is preserved.
- Inventory reports reflect actual transaction records.
- Unauthorised stock changes are rejected.

#### PHASE 7 — Logistics and Delivery

**Objective:** Coordinate commercial produce transportation.

Deliverables:

- Transporter profiles.
- Vehicle management.
- Driver management.
- Transport requests.
- Quotations.
- Transport assignments.
- Consignments.
- Dispatch.
- Delivery confirmation.
- Proof of delivery.
- Logistics reconciliation.

Acceptance criteria:

- Consignments are traceable.
- Dispatch quantities reconcile.
- Delivery quantities are recorded.
- Delivery discrepancies are visible.
- Transport costs can be linked to relevant transactions.

#### PHASE 8 — Finance and Reconciliation

**Objective:** Complete the commercial financial lifecycle.

Deliverables:

- Supplier payables.
- Customer receivables.
- Invoicing.
- Payment recording.
- Payment allocation.
- Expenses.
- Financial adjustments.
- Reconciliation.
- Transaction costing.
- Profitability reports.

Acceptance criteria:

- Supplier obligations can be calculated.
- Buyer balances are traceable.
- Payments are allocated correctly.
- Financial adjustments are audited.
- Duplicate payment allocations are prevented.
- Reports reconcile to source transactions.

#### PHASE 9 — Intelligence and Reporting

**Objective:** Provide useful management information.

Deliverables:

- Operational dashboards.
- Procurement reports.
- Supplier performance.
- Warehouse reports.
- Logistics reports.
- Financial reports.
- Programme reporting.
- Commodity analysis.
- CSV and Excel exports.
- PDF reporting.

Acceptance criteria:

- Reports use authorised data.
- Role-based visibility works.
- Totals reconcile with operational records.
- Exported reports are accurate.
- Reporting does not compromise tenant isolation.

#### PHASE 10 — Offline Operations and Integrations

**Objective:** Prepare the platform for rural and enterprise operating environments.

Deliverables:

- PWA installation.
- Offline data storage.
- Offline assignments.
- Queued submissions.
- Synchronisation engine.
- Conflict management.
- Idempotency.
- Sync status.
- Integration framework.
- Initial validated external integrations.

Acceptance criteria:

- Selected field operations work offline.
- Reconnection synchronises pending records.
- Duplicate submissions are prevented.
- Conflicts are identifiable.
- Failed synchronisation can recover.
- External integrations have proper authentication and error handling.

#### PHASE 11 — Commercial and Production Hardening

**Objective:** Prepare AgriFlow for real customers and production workloads.

Deliverables:

- Full security review.
- Tenant isolation testing.
- Performance testing.
- Load testing.
- Backup and restoration verification.
- Disaster recovery procedures.
- Monitoring.
- Logging.
- Error tracking.
- Operational documentation.
- Subscription validation.
- Customer onboarding workflows.
- Production deployment.
- User acceptance testing.

Acceptance criteria:

- No unresolved critical security issues.
- Tenant isolation tests pass.
- Backup restoration is demonstrated.
- Critical business workflows pass.
- Financial and inventory reconciliation is verified.
- Production monitoring operates.
- Operational documentation is complete.

#### PHASE 12 — Commercial Launch and Continuous Development

**Objective:** Establish a sustainable operating product.

Deliverables:

- Initial paying customers.
- Customer onboarding.
- Support procedures.
- Usage monitoring.
- Subscription management.
- Customer feedback process.
- Release management.
- Maintenance procedures.
- Product improvement roadmap.

Expansion must be driven by validated demand rather than feature accumulation.

---

## PART XIII — TESTING AND QUALITY ASSURANCE

### 23. Testing Strategy

Testing must accompany every development phase.

It must not be postponed until the end.

#### 23.1 Unit Testing

Test:

- Business rules.
- Validation.
- Calculations.
- Permissions.
- Financial logic.
- Inventory logic.
- Measurement conversions.
- Subscription rules.
- Module dependencies.

#### 23.2 Integration Testing

Test interactions between:

- Identity and organisations.
- Organisations and subscriptions.
- Marketplace and procurement.
- Procurement and aggregation.
- Aggregation and warehousing.
- Warehousing and logistics.
- Logistics and finance.
- Finance and reporting.

#### 23.3 Tenant Isolation Testing

This is a mandatory independent test category.

Attempt:

- Accessing another organisation's records.
- Modifying another organisation's data.
- Reading another tenant's documents.
- Accessing another tenant's reports.
- Reusing stale tenant context.
- Executing background jobs with incorrect tenant context.
- Accessing records through guessed identifiers.

All unauthorised attempts must fail.

#### 23.4 End-to-End Testing

Test complete user journeys:

- Individual registration.
- Organisation registration.
- Organisation membership.
- Module activation.
- Produce listing.
- Buyer enquiry.
- Offer acceptance.
- Procurement campaign.
- Produce collection.
- Warehouse receiving.
- Dispatch.
- Delivery.
- Payment recording.
- Reconciliation.

#### 23.5 Offline Testing

Simulate:

- Complete connectivity loss.
- Intermittent connectivity.
- Repeated submissions.
- Delayed synchronisation.
- Conflicting records.
- Application restart during pending synchronisation.

#### 23.6 Performance Testing

Test:

- Authentication.
- Dashboard loading.
- Marketplace search.
- Procurement queries.
- Inventory queries.
- Report generation.
- Large record sets.
- Concurrent transactions.

#### 23.7 Acceptance Gates

A development phase is not complete merely because the code exists.

Completion requires:

1. Implementation.
2. Automated tests.
3. Security checks.
4. Code review.
5. Documentation.
6. Acceptance criteria verification.
7. Evidence of successful execution.
8. Git commit and clean working tree.

---

## PART XIV — DEPLOYMENT AND INFRASTRUCTURE

### 24. Hosting Strategy

#### 24.1 Initial Hosting

AgriFlow will begin as a centrally hosted SaaS platform.

The initial environment should be affordable and simple to operate.

Recommended deployment components:

- Frontend application.
- Backend application.
- PostgreSQL database.
- Redis.
- Celery workers.
- Object storage.
- Reverse proxy.
- Monitoring.
- Automated backups.

Avoid overengineering the initial infrastructure.

#### 24.2 Environment Separation

Maintain separate environments:

**Development**

- Local development.
- Test databases.
- Mock integrations.
- Developer tools.

**Staging**

- Production-like configuration.
- Release testing.
- Acceptance testing.
- Migration testing.

**Production**

- Actual customers.
- Protected secrets.
- Restricted access.
- Monitoring.
- Automated backups.
- Controlled deployments.

Never use real customer production data casually in development.

#### 24.3 Deployment Model

Use Docker-based deployments.

The infrastructure must support:

- Repeatable builds.
- Versioned releases.
- Database migrations.
- Environment-specific configuration.
- Health checks.
- Rollback procedures.
- Controlled secrets.
- Application logging.

#### 24.4 Infrastructure Cost Management

Prioritise:

- Affordable shared infrastructure.
- Managed services where economically justified.
- Appropriate database sizing.
- Efficient background jobs.
- Controlled file storage.
- Usage monitoring.
- Cost visibility.

Do not purchase expensive enterprise infrastructure before customer demand justifies it.

---

### 25. Future Deployment Flexibility

AgriFlow should be designed for future deployment options without implementing all of them initially.

#### Model A: Central SaaS

Default deployment.

All customers use the central platform.

#### Model B: Dedicated Enterprise

A large organisation receives a dedicated environment.

Potential benefits:

- Dedicated resources.
- Custom integrations.
- Greater operational control.
- Specialised deployment arrangements.

#### Model C: Hybrid Deployment

A customer operates selected local infrastructure while synchronising with the central platform.

Potential uses:

- Rural collection centres.
- Organisations with unreliable connectivity.
- Sites with local operational requirements.

#### Model D: On-Premises

For institutions requiring customer-controlled infrastructure.

This will require separate deployment, update, backup and support arrangements.

These future options must not complicate the initial SaaS architecture unnecessarily.

---

## PART XV — BUSINESS OPERATIONS AND CUSTOMER SUCCESS

### 26. Customer Onboarding

AgriFlow must support structured onboarding.

For organisations:

1. Organisation registration.
2. Verification.
3. Administrator assignment.
4. Subscription selection.
5. Module activation.
6. User invitations.
7. Role assignment.
8. Operational configuration.
9. Initial data setup.
10. Training.
11. Go-live.

#### 26.1 Data Import

Support structured imports where appropriate.

Potential import formats:

- CSV.
- Excel.

Potential imported records:

- Suppliers.
- Farmers.
- Commodities.
- Warehouse records.
- Opening inventory.
- Existing transactions where migration is supported.

Imports must include validation, duplicate detection and error reporting.

Never silently import invalid records.

#### 26.2 Customer Support

The platform should eventually support:

- Customer support tickets.
- Issue categorisation.
- Support history.
- Customer communication.
- Escalation.
- Service status.
- Release announcements.

#### 26.3 Service Reliability

Define service targets after operational capacity is understood.

Monitor:

- Availability.
- API response times.
- Failed jobs.
- Database health.
- Synchronisation failures.
- Storage usage.
- Error rates.
- Integration failures.

---

## PART XVI — MARKET VALIDATION AND COMMERCIAL EXECUTION

### 27. Market Validation Before Full Development

Technical feasibility does not establish commercial viability.

Before committing to the full roadmap, UTS must validate actual demand.

#### 27.1 Competitor Research

Investigate:

- eMlimi.
- SmartMsika.
- Yanga.
- Chithumba Market Maker.
- Agro Acres Malawi.
- NAMIS.
- Other relevant agricultural technology and commodity-trading businesses.

Research:

- Actual operating capabilities.
- Customer segments.
- Business models.
- Pricing.
- Market positioning.
- Strengths.
- Weaknesses.
- Partnerships.
- Geographic coverage.
- Operational limitations.

Do not assume that a feature is absent because it is not visible on a public website.

Distinguish confirmed functionality from advertised functionality.

#### 27.2 Customer Discovery

Prioritise interviews with:

1. Commodity traders and aggregators.
2. Agricultural cooperatives.
3. Agro-processors and exporters.
4. NGOs and agricultural programmes.
5. Warehouses and transport operators.

Questions should investigate:

- How do they currently procure produce?
- How do they identify suppliers?
- How do they record purchases?
- How do they verify quantities and quality?
- How do they manage warehouses?
- How do they track deliveries?
- How do they pay suppliers?
- Which processes create the most operational difficulties?
- What software do they currently use?
- What would they pay to improve these processes?
- Would they participate in a pilot?

#### 27.3 Pilot Strategy

Identify one operationally realistic pilot customer.

The first pilot should demonstrate a complete commercial workflow rather than an impressive number of registered users.

Possible pilot:

A commodity trader operating procurement campaigns across several collection centres.

Demonstrate:

- Supplier registration.
- Procurement campaign.
- Collection.
- Weighing.
- Grading.
- Aggregation.
- Warehouse receiving.
- Dispatch.
- Delivery confirmation.
- Financial reconciliation.

The pilot should validate whether AgriFlow saves time, improves accountability and provides measurable commercial value.

#### 27.4 Commercial Validation Gate

Before approving broad implementation, establish:

- At least one credible pilot prospect.
- A defined operational problem.
- A willing decision-maker.
- A realistic implementation environment.
- Evidence of willingness to pay or a credible funded procurement route.
- A clear initial customer segment.

A signed pilot or paid deployment would provide stronger validation than expressions of interest alone.

---

## PART XVII — PRODUCT GOVERNANCE AND AGENT INSTRUCTIONS

### 28. Development Operating Model

UTS AgriFlow will be developed using a controlled engineering workflow.

The development team and AI coding agents must follow:

**PLAN → REVIEW → APPROVE → BUILD → VERIFY → DOCUMENT → COMMIT.**

#### 28.1 PLAN Mode

When instructed to PLAN:

- Inspect the existing repository.
- Read AGENTS.md.
- Read relevant documentation.
- Inspect existing implementation.
- Identify dependencies.
- Review architectural constraints.
- Identify affected modules.
- Identify risks.
- Propose implementation steps.
- Define tests.
- Define acceptance criteria.

Do not modify files unless explicitly instructed.

#### 28.2 BUILD Mode

When instructed to BUILD:

- Follow the approved plan.
- Respect architectural boundaries.
- Make the smallest coherent implementation.
- Preserve existing functionality.
- Add or update tests.
- Update documentation.
- Run required validation.
- Report changed files.
- Report test results.
- Report known limitations.

Do not silently expand scope.

#### 28.3 VERIFY Mode

Verification must establish:

- Correct functionality.
- Correct permissions.
- Correct tenant isolation.
- Correct business calculations.
- Correct database behaviour.
- Successful tests.
- No unintended regressions.
- Documentation consistency.

A successful code generation response is not proof of successful implementation.

#### 28.4 Architectural Change Control

If an agent identifies a problem with an approved architectural decision:

1. Stop the affected implementation.
2. Explain the problem.
3. Present alternatives.
4. Explain trade-offs.
5. Recommend an option.
6. Record the decision in an ADR after approval.

Agents must not independently replace core technology, introduce microservices, change tenancy architecture or redesign module boundaries.

#### 28.5 Agent Responsibilities

Agents may:

- Research.
- Plan.
- Implement approved scope.
- Write tests.
- Review code.
- Identify security issues.
- Update documentation.
- Prepare release evidence.

Agents must not:

- Invent completed functionality.
- Bypass tests.
- Disable security controls to make tests pass.
- Remove existing features without approval.
- Change production infrastructure without authorisation.
- Introduce unapproved dependencies without justification.
- Commit secrets.
- Change the commercial model independently.
- Treat assumptions as confirmed business requirements.

#### 28.6 Development Evidence

Each completed phase should have:

- Implementation summary.
- Changed-file inventory.
- Test results.
- Security verification.
- Known limitations.
- Documentation updates.
- Git commit reference.
- Remaining tasks.

Maintain an authoritative development status document.

---

## PART XVIII — PRODUCT DIFFERENTIATION AND FUTURE EXPANSION

### 29. Competitive Differentiation

AgriFlow should compete through operational completeness and flexibility.

Its strongest potential differentiators are:

#### 29.1 Marketplace Plus Operational Infrastructure

Competitors may provide market discovery or specific agricultural services.

AgriFlow should connect market opportunities to actual commercial execution.

#### 29.2 Flexible Organisation Modules

Customers should not be forced to purchase or use an entire enterprise platform.

#### 29.3 Individual and Organisational Participation

Individuals should participate across multiple organisations using one identity.

#### 29.4 Full Traceability

Commercial lots should be traceable to their original supplier contributions.

#### 29.5 Financial Accountability

Procurement, delivery, expenses and payments should be connected.

#### 29.6 Rural Accessibility

Offline-capable field operations should support real operating environments.

#### 29.7 Organisation-Owned Data

Organisations should retain ownership and control over their business records.

#### 29.8 Private and Public Operations

Customers should be able to operate entirely within private organisational environments or use the shared marketplace.

---

### 30. Future Expansion Opportunities

These are potential future directions, not initial development commitments.

- Agricultural input marketplaces.
- Input supplier management.
- Contract farming management.
- Agricultural programme management.
- Warehouse receipt integrations.
- Commodity exchange integrations.
- Export documentation support.
- Advanced agricultural traceability.
- Regional commodity trading.
- Agricultural market intelligence.
- Crop production planning.
- Weather information integrations.
- Agricultural financing integrations.
- AI-assisted procurement forecasting.
- Demand and supply forecasting.
- Mobile applications.
- SMS and USSD access.
- External agricultural data integrations.

Each capability must be justified by customer demand, commercial value and operational feasibility.

---

## PART XIX — RISK MANAGEMENT

### 31. Major Product Risks

| Risk | Mitigation |
|---|---|
| Strong existing competition | Differentiate through complete operational workflows |
| Insufficient marketplace activity | Acquire operational customers before pursuing nationwide adoption |
| Lack of paying customers | Validate willingness to pay before broad development |
| Poor connectivity | Offline-first field operations |
| Incorrect inventory records | Movement-based inventory and reconciliation |
| Financial disputes | Auditable financial records |
| Tenant data leakage | RLS, authorization and security testing |
| Operational complexity | Modular architecture and phased releases |
| High infrastructure costs | Centralised affordable hosting |
| Payment integration limitations | Begin with recorded payments and validated integrations |
| Fraud and false supplier information | Progressive verification and transaction histories |
| Inaccurate agricultural measurements | Explicit unit conversions and configurable grading |
| Regulatory exposure | Early legal and regulatory assessment |
| Excessive feature expansion | Controlled scope and formal approval |

---

## PART XX — SUCCESS MEASUREMENT

### 32. Product Performance Indicators

AgriFlow must measure actual business value.

#### 32.1 Commercial Metrics

- Registered paying organisations.
- Active individual users.
- Subscription revenue.
- Monthly recurring revenue.
- Customer acquisition.
- Subscription renewals.
- Customer retention.
- Revenue per organisation.
- Module adoption.
- Implementation costs.

#### 32.2 Marketplace Metrics

- Active suppliers.
- Active buyers.
- Active listings.
- Buyer requirements.
- Accepted offers.
- Completed transactions.
- Transaction value.
- Repeat transactions.

#### 32.3 Operational Metrics

- Procurement volume.
- Collection efficiency.
- Aggregation accuracy.
- Warehouse utilisation.
- Stock discrepancies.
- Delivery completion.
- Delivery discrepancies.
- Supplier payment turnaround.
- Reconciliation accuracy.

#### 32.4 Technical Metrics

- Application availability.
- API response times.
- Failed jobs.
- Synchronisation success.
- Error rates.
- Backup success.
- Security incidents.
- Infrastructure cost per active organisation.

Do not confuse registrations with genuine product adoption.

A successful product must demonstrate recurring usage and commercial value.

---

## PART XXI — FINAL ARCHITECTURAL DECISIONS

### 33. Approved Architecture Decision Register

The following decisions form the approved baseline.

| Decision | Approved direction |
|---|---|
| Product identity | UTS AgriFlow |
| Product category | Agricultural commerce and supply-chain platform |
| Initial market | Malawi |
| Architecture | Modular monolith |
| Hosting | Central-hosted SaaS |
| Tenancy | Shared multi-tenant infrastructure |
| Database | PostgreSQL |
| Tenant isolation | Application authorization + PostgreSQL RLS |
| Backend | Django + DRF |
| Frontend | Next.js + TypeScript |
| Background jobs | Celery + Redis |
| Deployment | Docker-based |
| User architecture | Individual and organisation accounts |
| Membership | Multiple organisations per individual |
| Modules | Independently configurable with dependencies |
| Marketplace | Optional shared marketplace module |
| Commercial model | Hybrid subscriptions + selected transaction fees |
| Access | Web + PWA |
| Offline operations | Supported for selected field workflows |
| Integrations | API-first |
| Financial model | Operational financial management and reconciliation |
| Future deployment | Dedicated, hybrid and on-premises options |
| Development approach | Phased and evidence-based |
| Architecture changes | Formal review and ADR |

### 34. Initial Implementation Priorities

Despite the full product vision, implementation must prioritise the following:

**Priority 1:** Identity, organisations, permissions and tenant isolation.

**Priority 2:** Subscriptions, module entitlements and configurable workspaces.

**Priority 3:** Agricultural supplier and commodity foundation.

**Priority 4:** Procurement and aggregation.

**Priority 5:** Warehousing and financial reconciliation.

**Priority 6:** Marketplace expansion and commercial network development.

This sequencing deliberately recognises that a paying organisation with a genuine operational problem is a better starting point than building a large public marketplace without established commercial participation.

The marketplace remains an essential part of the long-term product.

---

## PART XXII — AUTHORITATIVE PROJECT DIRECTIVE

### 35. Instructions to All Future Developers and AI Agents

UTS AgriFlow is an independent commercial product of Urodin Tech Systems.

The objective is to develop a secure, scalable, commercially sustainable agricultural technology platform that addresses real agricultural trade and supply-chain challenges, beginning in Malawi.

The architecture is deliberately modular, centrally hosted and multi-tenant.

The platform must accommodate both individuals and organisations. Organisations must be able to activate the business capabilities they require without being forced into a single rigid application workflow.

The marketplace, procurement, aggregation, warehousing, logistics, finance and intelligence capabilities must be interconnected while maintaining clear domain boundaries.

Development must prioritise security, tenant isolation, data integrity, traceability, offline reliability and operational usability.

The product must be engineered professionally, with complete documentation, automated testing, controlled releases and evidence-based verification.

#### Non-negotiable development rules

1. Do not compromise tenant isolation.
2. Do not implement business logic solely in the frontend.
3. Do not bypass module entitlement enforcement.
4. Do not introduce unnecessary architectural complexity.
5. Do not silently modify approved architecture.
6. Do not manipulate financial or inventory records without auditable transactions.
7. Do not assume continuous internet connectivity.
8. Do not introduce unvalidated payment integrations.
9. Do not invent completed features or test results.
10. Do not skip documentation and verification.
11. Do not develop future modules prematurely.
12. Do not compromise product independence from MOVA and OpsPilot.

#### Relationship with other UTS products

AgriFlow may learn from:

- **MOVA:** Flexible modules, customer-configurable capabilities and product usability.
- **OpsPilot:** Multi-tenancy, infrastructure discipline, security, auditability and future deployment flexibility.

However, AgriFlow must maintain its own:

- Product identity.
- Business domain.
- Database design.
- Architecture.
- Development roadmap.
- Commercial model.
- Repository.
- Deployment strategy.

Reuse proven engineering patterns where appropriate, not entire product architectures without justification.

#### Final Product Objective

UTS AgriFlow should ultimately provide an agricultural business with the ability to manage its commercial operations from supplier discovery and procurement through physical produce handling, inventory, transportation, delivery and financial reconciliation.

At the same time, it should provide farmers and independent agricultural participants with a practical way to connect to commercial opportunities.

The platform must be capable of serving a small cooperative, a commodity trader, a commercial processor or a large agricultural development programme without requiring a fundamentally different product for each.

**The goal is not to build another agricultural application. The goal is to build a commercially viable agricultural commerce and supply-chain platform that UTS can own, operate, scale and grow into a serious technology business.**

---

**Document End**

**UTS AgriFlow — Master Product & Engineering Blueprint v1.1**

**Authority:** Urodin Tech Systems  
**Status:** Approved baseline  
**Implementation:** Subject to the defined market-validation and development gates.