# Pressjet Subprocessors

> Draft, not in force. See [README.md](README.md).

Last updated [[EFFECTIVE_DATE]]

These third parties process personal data for the hosted Service. Pressjet gives at least 30 days'
notice before adding or replacing one, as the [DPA](dpa.md) describes.

| Subprocessor | Purpose | Data | Location | Safeguards |
| --- | --- | --- | --- | --- |
| Amazon Web Services, Inc. | Compute, networking, load balancing, logs and transactional email (Amazon SES) for the API and dashboard | Customer Content in memory while it is rendered; access logs; account data | [[AWS_REGION]] | AWS DPA, including Standard Contractual Clauses; ISO 27001 and SOC 2 |
| Stripe, Inc. | Payments, invoices and tax calculation | Billing contact, billing address, tax id and invoices. **Never Customer Content** | United States and Stripe's processing locations | Stripe DPA, including Standard Contractual Clauses; PCI DSS Level 1 |

For card data, Stripe acts as an independent controller under its own privacy policy.

Customer Content goes only to AWS. Stripe never receives it.
