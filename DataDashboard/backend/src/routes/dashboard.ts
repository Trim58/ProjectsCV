import { Router } from "express";
import { prisma } from "../lib/prisma.js";
import { asyncHandler } from "../lib/asyncHandler.js";

export const dashboardRouter = Router();

function latestByName(metrics: { name: string; value: number; recordedAt: Date }[], name: string) {
  return metrics.find((metric) => metric.name === name) ?? null;
}

function previousByName(
  metrics: { name: string; value: number; recordedAt: Date }[],
  name: string,
) {
  return metrics.filter((metric) => metric.name === name)[1] ?? null;
}

function change(current: number | undefined, previous: number | undefined) {
  if (current === undefined || previous === undefined || previous === 0) {
    return null;
  }
  return ((current - previous) / Math.abs(previous)) * 100;
}

dashboardRouter.get(
  "/summary",
  asyncHandler(async (_req, res) => {
    const metrics = await prisma.metric.findMany({
      orderBy: { recordedAt: "desc" },
      select: {
        id: true,
        name: true,
        category: true,
        value: true,
        unit: true,
        recordedAt: true,
      },
    });

    const mrr = latestByName(metrics, "Monthly Recurring Revenue");
    const prevMrr = previousByName(metrics, "Monthly Recurring Revenue");
    const customers = latestByName(metrics, "New Customers");
    const prevCustomers = previousByName(metrics, "New Customers");
    const activeUsers = latestByName(metrics, "Active Users");
    const prevUsers = previousByName(metrics, "Active Users");
    const tickets = latestByName(metrics, "Open Support Tickets");
    const prevTickets = previousByName(metrics, "Open Support Tickets");

    const byDate = (name: string) =>
      metrics
        .filter((metric) => metric.name === name)
        .sort((a, b) => a.recordedAt.getTime() - b.recordedAt.getTime())
        .map((metric) => ({
          date: metric.recordedAt.toISOString().slice(0, 10),
          value: metric.value,
        }));

    const revenueTrend = byDate("Monthly Recurring Revenue");
    const newCustomers = byDate("New Customers");
    const churnedCustomers = new Map(byDate("Churned Customers").map((point) => [point.date, point.value]));
    const customerTrend = newCustomers.map((point) => ({
      date: point.date,
      newCustomers: point.value,
      churned: churnedCustomers.get(point.date) ?? 0,
    }));

    res.json({
      kpis: [
        {
          key: "mrr",
          label: "Monthly Recurring Revenue",
          value: mrr?.value ?? 0,
          unit: "USD",
          change: change(mrr?.value, prevMrr?.value),
        },
        {
          key: "customers",
          label: "New Customers",
          value: customers?.value ?? 0,
          unit: "count",
          change: change(customers?.value, prevCustomers?.value),
        },
        {
          key: "users",
          label: "Active Users",
          value: activeUsers?.value ?? 0,
          unit: "count",
          change: change(activeUsers?.value, prevUsers?.value),
        },
        {
          key: "tickets",
          label: "Open Tickets",
          value: tickets?.value ?? 0,
          unit: "count",
          change: change(tickets?.value, prevTickets?.value),
          invert: true,
        },
      ],
      revenueTrend,
      customerTrend,
      recent: metrics.slice(0, 8),
    });
  }),
);
