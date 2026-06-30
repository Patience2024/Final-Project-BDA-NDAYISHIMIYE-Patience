// MongoDB aggregation queries for the AUCA e-commerce analytics project.
// Run with: mongosh ecommerce_analytics scripts/mongodb_queries.js

print("\n1. Top 10 best-selling products by quantity");
db.transactions.aggregate([
  { $unwind: "$items" },
  { $group: {
      _id: "$items.product_id",
      total_quantity: { $sum: "$items.quantity" },
      revenue: { $sum: "$items.subtotal" }
  }},
  { $sort: { total_quantity: -1 } },
  { $limit: 10 }
]).forEach(printjson);

print("\n2. Revenue by payment method");
db.transactions.aggregate([
  { $group: {
      _id: "$payment_method",
      total_revenue: { $sum: "$total" },
      transaction_count: { $sum: 1 }
  }},
  { $sort: { total_revenue: -1 } }
]).forEach(printjson);

print("\n3. Product revenue by category");
db.transactions.aggregate([
  { $unwind: "$items" },
  { $lookup: {
      from: "products",
      localField: "items.product_id",
      foreignField: "product_id",
      as: "product"
  }},
  { $unwind: "$product" },
  { $group: {
      _id: "$product.category_id",
      total_revenue: { $sum: "$items.subtotal" },
      total_quantity: { $sum: "$items.quantity" }
  }},
  { $sort: { total_revenue: -1 } },
  { $limit: 10 }
]).forEach(printjson);

print("\n4. User segmentation by purchase frequency");
db.transactions.aggregate([
  { $group: {
      _id: "$user_id",
      purchase_count: { $sum: 1 },
      total_spent: { $sum: "$total" }
  }},
  { $bucket: {
      groupBy: "$purchase_count",
      boundaries: [1, 2, 5, 10, 1000000],
      default: "Other",
      output: {
        users: { $sum: 1 },
        average_spent: { $avg: "$total_spent" },
        max_spent: { $max: "$total_spent" }
      }
  }}
]).forEach(printjson);

print("\n5. Conversion rate by device type from session documents");
db.sessions.aggregate([
  { $group: {
      _id: "$device_profile.type",
      sessions: { $sum: 1 },
      converted_sessions: { $sum: { $cond: [ { $eq: ["$conversion_status", "converted"] }, 1, 0 ] } }
  }},
  { $project: {
      sessions: 1,
      converted_sessions: 1,
      conversion_rate: { $multiply: [ { $divide: ["$converted_sessions", "$sessions"] }, 100 ] }
  }},
  { $sort: { conversion_rate: -1 } }
]).forEach(printjson);
