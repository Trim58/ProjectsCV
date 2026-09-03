import type { Request } from "express";
import jwt from "jsonwebtoken";

const secret = () => {
  const value = process.env.JWT_SECRET;
  if (!value) {
    throw new Error("JWT_SECRET is not set");
  }
  return value;
};

export type TokenPayload = {
  userId: string;
  email: string;
};

export function signToken(payload: TokenPayload) {
  return jwt.sign(payload, secret(), { expiresIn: "7d" });
}

export function verifyToken(token: string) {
  return jwt.verify(token, secret()) as TokenPayload;
}

export function readBearerToken(req: Request) {
  const header = req.headers.authorization;
  if (!header?.startsWith("Bearer ")) {
    return null;
  }
  return header.slice("Bearer ".length);
}
