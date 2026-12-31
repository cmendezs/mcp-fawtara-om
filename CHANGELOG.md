# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

---

## [0.1.0] - 2026-12-31

### Added

- First version: PINT OM 1.0.1 billing and self-billing (UBL 2.1).
- Tools to build, parse and validate invoices, validate Tax Data Documents, read
  code lists, decode the transaction type, check a VATIN and give the mandate date.
- Validation runs the official rules from folders the operator supplies; without
  them the result is `unavailable`.

### Not included

- QR code, Tax Data Document building and transmission.
- Profit margin, special zone and third-party invoices.
- Standard rated invoices in a currency other than OMR (the official rules
  contradict each other for this case).
