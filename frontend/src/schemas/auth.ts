import { z } from 'zod'

export const loginResponseSchema = z.object({
  access: z.string(),
})

export type LoginResponse = z.infer<typeof loginResponseSchema>

export const membershipSchema = z.object({
  household_id: z.string().uuid(),
  household_name: z.string(),
  role: z.enum(['owner', 'member']),
  member_id: z.string().uuid(),
})

export const meResponseSchema = z.object({
  id: z.number(),
  email: z.string().email(),
  primary_household_id: z.string().uuid().nullable(),
  memberships: z.array(membershipSchema),
})

export type MeResponse = z.infer<typeof meResponseSchema>

export const loginFormSchema = z.object({
  email: z.string().email('Enter a valid email'),
  password: z.string().min(1, 'Password is required'),
})

export type LoginFormValues = z.infer<typeof loginFormSchema>

export const registerFormSchema = z
  .object({
    email: z.string().email('Enter a valid email'),
    password: z.string().min(8, 'At least 8 characters'),
    password_confirm: z.string().min(1, 'Confirm your password'),
  })
  .refine((data) => data.password === data.password_confirm, {
    message: 'Passwords do not match',
    path: ['password_confirm'],
  })

export type RegisterFormValues = z.infer<typeof registerFormSchema>
