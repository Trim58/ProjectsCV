import { Router } from "express";
import { z } from "zod";
import { prisma } from "../lib/prisma.js";
import { asyncHandler } from "../lib/asyncHandler.js";

export const metricsRouter = Router();

const metricSchema = z.object({
  name: z.string().min(2).max(120),
  category: z.enum(["revenue", "customers", "engagement", "support"]),
  value: z.number().finite(),
  unit: z.string().min(1).max(20),
  recordedAt: z.coerce.date(),
  notes: z.string().max(500).optional().nullable(),
});

metricsRouter.get(
  "/",
  asyncHandler(async (req, res) => {
    const category = typeof req.query.category === "string" ? req.query.category : undefined;
    const search = typeof req.query.search === "string" ? req.query.search : undefined;

    const metrics = await prisma.metric.findMany({
      where: {
        ...(category ? { category } : {}),
        ...(search
          ? {
              OR: [
                { name: { contains: search, mode: "insensitive" } },
                { notes: { contains: search, mode: "insensitive" } },
              ],
            }
          : {}),
      },
      orderBy: { recordedAt: "desc" },
      include: {
        createdBy: { select: { id: true, name: true, email: true } },
      },
    });

    res.json({ metrics });
  }),
);

metricsRouter.post(
  "/",
  asyncHandler(async (req, res) => {
    const parsed = metricSchema.safeParse(req.body);
    if (!parsed.success) {
      res.status(400).json({ error: "Check name, category, value, unit, and date" });
      return;
    }

    const metric = await prisma.metric.create({
      data: {
        ...parsed.data,
        createdById: req.user!.id,
      },
      include: {
        createdBy: { select: { id: true, name: true, email: true } },
      },
    });

    res.status(201).json({ metric });
  }),
);

metricsRouter.patch(
  "/:id",
  asyncHandler(async (req, res) => {
    const parsed = metricSchema.partial().safeParse(req.body);
    if (!parsed.success) {
      res.status(400).json({ error: "Invalid metric fields" });
      return;
    }

    const existing = await prisma.metric.findUnique({ where: { id: req.params.id } });
    if (!existing) {
      res.status(404).json({ error: "Metric not found" });
      return;
    }

    const metric = await prisma.metric.update({
      where: { id: req.params.id },
      data: parsed.data,
      include: {
        createdBy: { select: { id: true, name: true, email: true } },
      },
    });

    res.json({ metric });
  }),
);

metricsRouter.delete(
  "/:id",
  asyncHandler(async (req, res) => {
    const existing = await prisma.metric.findUnique({ where: { id: req.params.id } });
    if (!existing) {
      res.status(404).json({ error: "Metric not found" });
      return;
    }

    await prisma.metric.delete({ where: { id: req.params.id } });
    res.status(204).send();
  }),
);
