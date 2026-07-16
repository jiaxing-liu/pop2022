export class ContractValidationError extends Error {
  readonly code = "contract_validation_failed";

  constructor(message: string) {
    super(message);
    this.name = "ContractValidationError";
  }
}
