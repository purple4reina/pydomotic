# CHANGELOG

## Unreleased

## 1.6.1
### Bug Fixes
+ Get the AQI from the AirNow web service that replaces the one AirNow retired
  on October 1, 2026. The retired one returns a `410`.

## 1.6.0
### Features
+ Add the `token_store` option to the tuya provider. Clients that use the same
  S3 object as their token store share one Tuya token, so that they do not
  cancel each other's token by logging in.

## 1.5.0
### Breaking Changes
+ A webhook request now runs only the components whose webhook trigger matches
  the request, instead of every component. Scheduled runs skip every component
  that has a webhook trigger. A request whose path matches no component gets a
  `404`.

### Features
+ Add support for webhook tokens. When a token is set, the request must send the
  header `Authorization: Bearer <token>`, or it gets a `401` and nothing runs.
    ```yaml
    - if:
        webhook:
          path: /new-release
          token: ${env:RELEASE_WEBHOOK_TOKEN}
      then:
        turn-on: party-lights
    ```

## 1.4.1
### Bug Fixes
+ Fix issue where devices aliases were not being recognized when parsing
  components yaml.

## 1.4.0
### Features
+ Add support for device aliases. This allows you to use a custom name to
  represent a group of devices. For example, the two components below are
  equivalent.
    ```yaml
    aliases:
      lights:
        - light-A
        - light-B
        - light-C

    automations:
      explicit:
        enabled: true
        components:
          - if:
              time: 12:00pm
            then:
              turn-on: light-A, light-B, light-C
          - if:
              time: 12:00pm
            then:
              turn-on: lights
    ```

## 1.3.1
### Bug Fixes
+ Add missing time import for ecobee providers.

## 1.3.0
### Features
+ Add support for Ecobee providers.

## 1.2.0
### Features
+ Add optional timeout to all Airthings API calls.

## 1.1.0
### Features
+ Add optional timeout to all Tuya API calls.

## 1.0.0
Initial release :tada:
