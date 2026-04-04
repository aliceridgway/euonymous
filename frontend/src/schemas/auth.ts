import { z } from 'zod'

export const loginResponseSchema = z.object({
  access: z.string(),
})

export type LoginResponse = z.infer<typeof loginResponseSchema>

export const meResponseSchema = z.object({
  id: z.number(),
  email: z.string().email(),
})

export type MeResponse = z.infer<typeof meResponseSchema>

export const loginFormSchema = z.object({
  email: z.string().email('Enter a valid email'),
  password: z.string().min(1, 'Password is required'),
})

export type LoginFormValues = z.infer<typeof loginFormSchema>
