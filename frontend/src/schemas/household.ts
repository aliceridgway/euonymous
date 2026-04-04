import { z } from 'zod'

export const householdRowSchema = z.object({
  id: z.string().uuid(),
  name: z.string(),
  role: z.enum(['owner', 'member']),
  member_id: z.string().uuid(),
})

export type HouseholdRow = z.infer<typeof householdRowSchema>

export const householdDetailSchema = householdRowSchema.extend({
  other_members: z.array(
    z.object({
      member_id: z.string().uuid(),
      email: z.string().email(),
    }),
  ),
})

export type HouseholdDetail = z.infer<typeof householdDetailSchema>

export const acceptInvitationResponseSchema = z.object({
  household_id: z.string().uuid(),
  membership_created: z.boolean(),
})

export const leaveHouseholdResponseSchema = z.object({
  left: z.boolean(),
  primary_household_selection_required: z.boolean(),
  remaining_household_ids: z.array(z.string().uuid()),
})
