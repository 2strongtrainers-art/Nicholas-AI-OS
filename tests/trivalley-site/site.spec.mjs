import { errors, expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const heroId = "#tv-coaching-hero";
const shopPath = "/fitness-guides";
const coachingPath = "/coaching";
const resultsPath = "/results";
const onlineServicePath = "/service-page/elite-online-personal-coaching";
const inPersonServicePath = "/service-page/1-on-1-in-person-training-single-session";
const assessmentPath = "/service-page/start-here-elite-assessment";
const qaQuery = "?utm_source=trivalley_qa";
const searchTitles = [
  ["/", "Personal Training & Online Strength Coaching | TriValley.fit"],
  [coachingPath, "Personal Training in San Ramon & Dublin | TriValley.fit"],
  [shopPath, "Dumbbell & TRX Workout Guides | TriValley.fit"],
  [inPersonServicePath, "One-on-One Personal Training | San Ramon & Dublin, CA"],
];
const guides = [
  {
    name: "Four-Week Dumbbell Strength Starter",
    slug: "four-week-dumbbell-strength-starter",
    price: "$39.00",
    searchTitle: "4-Week Dumbbell Workout Plan for Beginners | TriValley.fit",
  },
  {
    name: "TRX Suspension Strength",
    slug: "trx-suspension-strength",
    price: "$39.00",
  },
  {
    name: "Shoulder Rehab Companion",
    slug: "shoulder-rehab-companion",
    price: "$19.00",
  },
];

async function openHome(page) {
  await page.goto("/" + qaQuery, { waitUntil: "load" });
  const hero = page.locator(heroId);
  await expect(hero.getByRole("heading", { level: 1 })).toHaveText(
    "Personal training in the Tri-Valley. Online coaching.",
  );
  return hero;
}

async function openProduct(page, guide) {
  await page.goto(`/product-page/${guide.slug}${qaQuery}`, { waitUntil: "load" });
  await expect(page.getByRole("heading", { name: guide.name, exact: true })).toBeVisible();
}

async function activateWixControl(control, outcome) {
  await control.click();
  try {
    await outcome.waitFor({ state: "visible", timeout: 6_000 });
  } catch (error) {
    if (!(error instanceof errors.TimeoutError)) throw error;
    // Wix can render these buttons before their interactive handlers are ready.
    if (!(await outcome.isVisible())) await control.click();
    await expect(outcome).toBeVisible();
  }
}

test("coaching homepage renders, fits the viewport, and passes scoped accessibility checks", async ({ page }) => {
  const hero = await openHome(page);
  await expect(hero.getByText("Train one-on-one with Nick in San Ramon or Dublin, or work with him online.")).toBeVisible();
  const photo = hero.getByRole("img", { name: /boxing mitts/ });
  await expect.poll(() => photo.evaluate(img => img.complete && img.naturalWidth > 0)).toBe(true);
  for (const name of ["Apply for Local Coaching", "Shop Fitness Guides"]) {
    const button = hero.getByRole("link", { name, exact: true });
    await expect(button).toBeVisible();
    const fit = await button.evaluate(el => {
      const { left, right, height } = el.getBoundingClientRect();
      return left >= 0 && right <= document.documentElement.clientWidth && height >= 44;
    });
    expect(fit, `${name} should fit the viewport with a usable touch target`).toBe(true);
  }
  const offer = page.locator("#tv-dumbbell-starter-v21");
  await expect(offer.getByRole("heading", { name: /Your dumbbells/ })).toBeVisible();
  expect(await offer.evaluate(el => (
    (document.querySelector("#tv-coaching-hero").compareDocumentPosition(el) &
      Node.DOCUMENT_POSITION_FOLLOWING) !== 0
  ))).toBe(true);
  await expect(hero.getByRole("link", { name: "explore your coaching options", exact: true }))
    .toHaveCSS("text-decoration-line", "underline");
  const accessibility = await new AxeBuilder({ page }).include(heroId)
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
  expect(accessibility.violations.map(({ id, nodes }) => ({
    id, targets: nodes.map(node => node.target),
  }))).toEqual([]);
});

test("local coaching starts with the application and offers the $297 assessment", async ({ page }) => {
  const hero = await openHome(page);
  await hero.getByRole("link", { name: "Apply for Local Coaching", exact: true }).click();
  await expect(page).toHaveURL(url => url.pathname === coachingPath && url.hash === "#tv-coaching-application");
  await expect(page.getByRole("heading", { name: "Local coaching application", exact: true })).toBeFocused();
  await expect(page.getByRole("button", { name: "Get My Coaching Recommendation", exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Assessment Details", exact: true }).click();
  await expect(page).toHaveURL(url => url.pathname === assessmentPath);
  await expect(page.getByRole("heading", { name: "Start Here: Elite Assessment", exact: true })).toBeVisible();
  await expect(page.getByText("$297", { exact: true }).first()).toBeVisible();
  await page.waitForLoadState("load");
  const calendar = page.getByRole("heading", { name: /^Select a date and time$/i });
  await activateWixControl(page.getByRole("link", { name: "Book Now", exact: true }).first(), calendar);
  await expect(page).toHaveURL(url => url.pathname === "/booking-calendar/start-here-elite-assessment");
});

test("online coaching links to live Stripe enrollment at $497 per month", async ({ page }) => {
  const hero = await openHome(page);
  await hero.getByRole("link", { name: "explore your coaching options", exact: true }).press("Enter");
  await expect(page).toHaveURL(url => url.pathname === "/coaching");
  const enroll = page.getByRole("link", { name: "Start Online Coaching — $497/month", exact: true });
  await expect(enroll).toBeVisible();
  await expect(enroll).toHaveAttribute("href", /^https:\/\/buy\.stripe\.com\/[^/?#]+/);
});

test("the public online coaching service explains direct enrollment", async ({ page }) => {
  await page.goto(onlineServicePath + qaQuery, { waitUntil: "load" });
  await expect(page).toHaveTitle("Online Strength Coaching with Nick Kaplan | TriValley.fit");
  await expect(page.getByRole("heading", { name: "Elite Online Personal Coaching", exact: true })).toBeVisible();
  const directEnrollment = page.getByText(/new online-only clients: .*enroll directly in monthly coaching/i);
  await expect(directEnrollment.filter({ visible: true }).first()).toBeVisible();
  await expect(page.getByText(/complete the short application|apply before booking/i)).toHaveCount(0);
  const enroll = page.getByRole("link", { name: "Start Online Coaching — $497/month", exact: true });
  await expect(enroll).toBeVisible();
  await expect(enroll).toHaveAttribute("href", "https://buy.stripe.com/dRm28sfiqb7ggrt4U2f3a00");
});

for (const route of [coachingPath, resultsPath]) {
  test(`the public ${route} page links to both coaching services`, async ({ page }) => {
    await page.goto(route + qaQuery, { waitUntil: "load" });
    const content = page.getByRole("navigation", { name: "Explore coaching services", exact: true });
    const online = content.getByRole("link", { name: "Explore online coaching", exact: true });
    const inPerson = content.getByRole("link", { name: "Explore one-on-one personal training", exact: true });
    await expect(online).toBeVisible();
    await expect(online).toHaveAttribute("href", onlineServicePath);
    await online.click({ trial: true });
    await expect(inPerson).toBeVisible();
    await expect(inPerson).toHaveAttribute("href", inPersonServicePath);
    await inPerson.click({ trial: true });
  });
}

for (const [route, title] of searchTitles) {
  test(`the public ${route} page renders its search title`, async ({ page }) => {
    await page.goto(route + qaQuery, { waitUntil: "load" });
    await expect(page).toHaveTitle(title);
  });
}

test("the homepage shop link shows all three guide listings", async ({ page }) => {
  const hero = await openHome(page);
  await hero.getByRole("link", { name: "Shop Fitness Guides", exact: true }).click();
  await expect(page).toHaveURL(url => url.pathname === shopPath);
  for (const guide of guides) {
    const listing = page.locator(`#tv-guide-chooser a[href="/product-page/${guide.slug}"]`);
    await expect(listing).toBeVisible();
    await expect(listing).toHaveAttribute("href", `/product-page/${guide.slug}`);
  }
});

for (const guide of guides) {
  test(`${guide.name} shows its price and opens a readable sample`, async ({ page }) => {
    await openProduct(page, guide);
    if (guide.searchTitle) await expect(page).toHaveTitle(guide.searchTitle);
    const price = page.locator('[data-hook="product-prices-wrapper"]');
    await expect(price.getByText(guide.price, { exact: true })).toBeVisible();
    const sample = price.getByRole("link", {
      name: `Preview a Sample for ${guide.name} (opens in a new tab)`, exact: true,
    });
    await expect(sample).toBeVisible();
    const [preview] = await Promise.all([page.waitForEvent("popup"), sample.click()]);
    await expect(preview).toHaveURL(/^https:\/\/static\.wixstatic\.com\/media\/.+\.jpg$/);
    await expect.poll(() => preview.locator("img").evaluate(img => img.naturalWidth))
      .toBeGreaterThanOrEqual(600);
    await preview.close();
    await expect(page.getByRole("button", { name: "Add to Cart", exact: true })).toBeEnabled();
  });
}

// This business toolkit is sold through its own Wix product page, not the fitness-guide gallery.
// Keep the check read-only on every run; never add to cart, create orders, or trigger buyer email.
test("Inquiry Desk has a live $59 Wix digital-product page", async ({ page }) => {
  const product = {
    name: "Inquiry Desk | 7-Day Booking Follow-Up Kit",
    slug: "inquiry-desk-7-day-booking-follow-up-kit",
  };
  await openProduct(page, product);
  const price = page.locator('[data-hook="product-prices-wrapper"]');
  await expect(price.getByText("$59.00", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Add to Cart", exact: true }))
    .toBeEnabled();
});

test("the Dumbbell guide can enter a temporary cart and reach the checkout control", async ({ page }) => {
  test.skip(process.env.TRIVALLEY_READ_ONLY === "1", "Scheduled checks leave carts empty");
  await openProduct(page, guides[0]);
  await expect(page.getByRole("link", { name: /Preview a Sample for Four-Week Dumbbell/ })).toBeVisible();
  const viewCart = page.getByRole("button", { name: /^(view|go to) cart$/i })
    .or(page.getByRole("link", { name: /^(view|go to) cart$/i })).filter({ visible: true });
  const checkoutLink = page.getByRole("link", { name: "Checkout", exact: true }).filter({ visible: true });
  const checkoutButton = page.getByRole("button", { name: /^(secure )?checkout$/i }).filter({ visible: true });
  const checkout = checkoutLink.or(checkoutButton);
  const cartWithItems = page.getByRole("button", { name: /^Cart with [1-9]\d* items?$/i }).filter({ visible: true });
  await activateWixControl(page.getByRole("button", { name: "Add to Cart", exact: true }),
    checkout.or(viewCart).or(cartWithItems).first());
  if (!(await checkout.first().isVisible())) {
    if (await viewCart.first().isVisible()) {
      await viewCart.first().click();
    } else {
      // The header count can update before the drawer exposes its checkout link.
      // Follow Wix's cart URL in this session instead of clicking through the drawer.
      const href = await cartWithItems.first().getAttribute("href");
      expect(href, "A populated cart should expose its canonical URL").toBeTruthy();
      const cartUrl = new URL(href, page.url());
      expect(cartUrl.origin).toBe(new URL(page.url()).origin);
      expect(cartUrl.pathname).toBe("/cart-page");
      await page.goto(cartUrl.href, { waitUntil: "load" });
    }
  }
  await expect(checkout.first()).toBeEnabled();
  if (await checkoutLink.first().isVisible()) {
    const validPath = await checkoutLink.first().evaluate(el => {
      const url = new URL(el.getAttribute("href"), location.origin);
      return url.origin === location.origin && url.pathname === "/checkout";
    });
    expect(validPath, "The checkout link should stay on the Wix checkout route").toBe(true);
  }
});

// WCAG 2.5.3 is outside the older wcag21aa-scoped hero check above.
test("audited controls retain visible names and cart controls have names", async ({ page }) => {
  for (const route of ["/", "/coaching", "/fitness-guides"]) {
    await page.goto(route + qaQuery, { waitUntil: "load" });
    await expect(page.locator("#tv-ask-nick-launch")).toBeVisible();
    const result = await new AxeBuilder({ page })
      .withRules(["label-content-name-mismatch", "aria-command-name"]).analyze();
    expect(result.violations.map(({ id, nodes }) => ({
      id, targets: nodes.map(node => node.target),
    }))).toEqual([]);
  }
});
