# Milestone 18 — Mobile Data Readiness Console

## Objective

Make the H4/H1/M15 readiness diagnostic usable from a phone without requiring browser developer tools or manual Authorization-header construction.

## Changes

The existing private `/collect` page now includes:
- The existing closed-candle collection control.
- An H4 history-window selector (50–250).
- A dedicated “Check H4/H1/M15 data readiness” action.
- A result panel showing counts, oldest/latest timestamps, coverage, provider and freshness from the readiness API.

The private admin token is entered in the existing password field, sent only in the Authorization header, and cleared after the request. It is not put in the URL or local storage.

## Use

Open the private collection page over HTTPS, enter the private admin token, choose the H4 window, and tap the readiness button. A ready result means the stored history meets the count and provider-consistency requirements for historical analysis; freshness is reported separately.

## Safety

The page remains private/noindex and the endpoint remains bearer-token protected. The readiness action is read-only. It does not fetch provider data, consume provider quota, or submit orders.
