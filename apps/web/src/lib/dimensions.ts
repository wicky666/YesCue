/** PRD optional endorsement dimensions — keep UI aligned with API contract. */
export const ENDORSEMENT_DIMENSIONS = [
  "general",
  "technical_value",
  "commercial_potential",
  "worth_studying",
  "used_in_practice",
  "useful",
] as const;

export type EndorsementDimension = (typeof ENDORSEMENT_DIMENSIONS)[number];
