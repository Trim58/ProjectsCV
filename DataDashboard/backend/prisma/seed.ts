import "dotenv/config";
import bcrypt from "bcryptjs";
import { PrismaClient } from "@prisma/client";

const prisma = new PrismaClient();

const CATEGORIES = {
  revenue: "revenue",
  customers: "customers",
  engagement: "engagement",
  support: "support",
} as const;

function weeksAgo(weeks: number) {
  const date = new Date();
  date.setUTCHours(12, 0, 0, 0);
  date.setUTCDate(date.getUTCDate() - weeks * 7);
  return date;
}

function round(value: number, digits = 0) {
  const factor = 10 ** digits;
  return Math.round(value * factor) / factor;
}

async function main() {
  await prisma.metric.deleteMany();
  await prisma.user.deleteMany();

  const passwordHash = await bcrypt.hash("password123", 10);

  const alex = await prisma.user.create({
    data: {
      email: "alex@nimbus.dev",
      name: "Alex Rivera",
      passwordHash,
      role: "ADMIN",
    },
  });

  await prisma.user.create({
    data: {
      email: "sam@nimbus.dev",
      name: "Sam Chen",
      passwordHash,
      role: "USER",
    },
  });

  const metrics = [];

  for (let week = 15; week >= 0; week -= 1) {
    const recordedAt = weeksAgo(week);
    const growth = 15 - week;

    metrics.push(
      {
        name: "Monthly Recurring Revenue",
        category: CATEGORIES.revenue,
        value: round(84200 + growth * 1850 + Math.sin(week / 2) * 2400),
        unit: "USD",
        recordedAt,
        notes: week === 0 ? "Includes new enterprise seat expansion" : null,
        createdById: alex.id,
      },
      {
        name: "New Customers",
        category: CATEGORIES.customers,
        value: round(18 + growth * 0.4 + Math.sin(week) * 4),
        unit: "count",
        recordedAt,
        createdById: alex.id,
      },
      {
        name: "Churned Customers",
        category: CATEGORIES.customers,
        value: round(3 + Math.abs(Math.cos(week / 1.5) * 2)),
        unit: "count",
        recordedAt,
        createdById: alex.id,
      },
      {
        name: "Active Users",
        category: CATEGORIES.engagement,
        value: round(4120 + growth * 95 + Math.sin(week / 3) * 180),
        unit: "count",
        recordedAt,
        createdById: alex.id,
      },
      {
        name: "Open Support Tickets",
        category: CATEGORIES.support,
        value: round(27 - growth * 0.3 + Math.abs(Math.sin(week) * 8)),
        unit: "count",
        recordedAt,
        createdById: alex.id,
      },
      {
        name: "Net Promoter Score",
        category: CATEGORIES.engagement,
        value: round(41 + growth * 0.6 + Math.sin(week / 2.2) * 3, 1),
        unit: "score",
        recordedAt,
        createdById: alex.id,
      },
    );
  }

  await prisma.metric.createMany({ data: metrics });
  console.log(`Seeded ${metrics.length} metrics and 2 users`);
}

main()
  .catch((error) => {
    console.error(error);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
