Feature: VPC Creation

  Scenario: Create VPC with valid input
    Given a VPC input json file
    When I call the VPC creation API
    Then the VPC should be successfully created