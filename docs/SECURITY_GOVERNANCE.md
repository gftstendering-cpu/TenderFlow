# Security and Governance

## Authentication
JWT bearer authentication with password hashing. Production must use rotated secrets, TLS, short-lived access tokens, refresh-token controls, and MFA options.

## Authorization
Role and department models are structurally represented. Production requires deny-by-default endpoint policies, object-level authorization, commercial data segregation, and partner portal isolation.

## Tenant Isolation
All implemented tender and workflow queries are tenant scoped. PostgreSQL row-level security should be considered as defense in depth.

## Data Classification
Public, Internal, Confidential, and Restricted Commercial. Restricted Commercial content must be limited to authorized commercial, finance, management, and approved bid roles.

## Audit Logging
Key authentication, tender, workflow, approval, and status actions are logged. Production logs should be immutable, monitored, and retained under an approved schedule.

## Backup and Recovery
Use encrypted automated PostgreSQL backups, point-in-time recovery, tested restore procedures, and geographically appropriate storage.

## Incident Response
Define severity levels, containment, evidence preservation, customer notification, regulatory assessment, and post-incident review.

## Retention
Configure customer-specific retention and legal hold. Avoid indefinite retention by default.

## UAE PDPL
Before launch, complete a UAE PDPL assessment covering lawful processing, transparency, data subject rights, processor agreements, cross-border transfers, security safeguards, breach handling, and retention.

## Confidentiality
Do not upload client information without authorization. Use contractual confidentiality controls, access reviews, encryption, secure deletion, and customer-specific segregation.
