# Data Model
Implemented tables: Tenant, User, Tender, generic tenant-scoped workflow Item, and AuditLog. The generic Item table supports tasks, requirements, proposal sections, clarifications, partner quotes, documents, BOQ, approvals, and risk items for MVP speed.

Target normalized expansion: Role, Department, TenderStage, ChecklistRequirement, ProposalTemplate, ProposalSection, ProposalInput, Clarification, PartnerQuote, Document, BOQItem, Approval, RiskReview, RiskItem, Notification, and AuditLog. Every tenant-owned record must include `tenant_id`.
