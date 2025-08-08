Feature: Subnet Creation

  Scenario: Create a Subnet in a VPC
    Given a Subnet input json file
    When I call the Subnet creation API
    Then the Subnet should be successfully created
