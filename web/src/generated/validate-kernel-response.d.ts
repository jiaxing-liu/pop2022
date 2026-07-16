export interface ValidationIssue { instancePath: string; schemaPath: string; keyword: string; params: Record<string, unknown>; message?: string; }
declare const validate: ((data: unknown) => boolean) & { errors?: ValidationIssue[] | null };
export default validate;
