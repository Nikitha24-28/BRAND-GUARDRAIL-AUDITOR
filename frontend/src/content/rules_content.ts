export interface RuleContent {
  title: string;
  whatWeFound: string;
  whyItMatters: string;
  howToFix: string;
}

export const RULES_CONTENT: Record<string, RuleContent> = {
  "URL-001": {
    title: "This ad sends people to a page that doesn't work",
    whatWeFound: "The landing page returned an error or failed to load.",
    whyItMatters: "Paying for clicks that land on broken pages wastes ad spend and frustrates shoppers.",
    howToFix: "Update the ad's final URL to a live, working page on your site.",
  },
  "URL-002": {
    title: "This ad goes through too many redirects",
    whatWeFound: "The landing page URL bounces through multiple redirects before loading.",
    whyItMatters: "Extra redirects slow down page loads and can cause mobile visitors to drop off.",
    howToFix: "Link the ad directly to the final destination URL.",
  },
  "URL-003": {
    title: "This ad points to an unapproved website",
    whatWeFound: "The landing page domain is not on your approved domains list.",
    whyItMatters: "Sending traffic to an unapproved domain risks brand trust and policy violations.",
    howToFix: "Change the final URL to one of your approved brand domains.",
  },
  "URL-004": {
    title: "This ad sends traffic to an excluded page",
    whatWeFound: "The landing page matches a URL pattern you marked as excluded (such as /careers).",
    whyItMatters: "Non-commercial pages like careers or admin areas rarely convert paid search traffic.",
    howToFix: "Point the ad to a relevant product or campaign landing page instead.",
  },
  "URL-005": {
    title: "This landing page is not using secure HTTPS",
    whatWeFound: "The final URL uses plain HTTP instead of HTTPS.",
    whyItMatters: "Browsers warn visitors about insecure pages, hurting trust and conversion rates.",
    howToFix: "Update the ad's final URL to use https://.",
  },
  "URL-006": {
    title: "This landing page is hidden from search engines",
    whatWeFound: "The page contains a 'noindex' tag telling search engines not to index it.",
    whyItMatters: "Noindex pages are often staging or internal pages not meant for public ad traffic.",
    howToFix: "Remove the noindex tag if the page is public, or link to a public landing page.",
  },
  "URL-007": {
    title: "This page loads, but says the item isn't available",
    whatWeFound: "The page loaded without an HTTP error, but its text says it is out of stock or not found.",
    whyItMatters: "Sending paid clicks to unavailable products wastes budget and hurts customer experience.",
    howToFix: "Pause the ad or update its final URL to an in-stock product or category page.",
  },
  "URL-008": {
    title: "This landing page loads slowly",
    whatWeFound: "The page took longer than your speed threshold to respond.",
    whyItMatters: "Slow pages increase bounce rates and lower Google Ads Quality Score.",
    howToFix: "Ask your web team to optimize images, caching, or server response time.",
  },
  "BRAND-001": {
    title: "A competitor's name appears in your ad copy",
    whatWeFound: "One of your headlines or descriptions mentions a competitor brand.",
    whyItMatters: "Using competitor names in ad text can trigger trademark issues and confuse shoppers.",
    howToFix: "Remove the competitor's name and focus on your own brand's strengths.",
  },
  "BRAND-002": {
    title: "A banned phrase appears in your ad copy",
    whatWeFound: "Your ad text includes a phrase you marked as off-limits.",
    whyItMatters: "Banned phrases can violate company compliance rules or ad platform policies.",
    howToFix: "Rewrite the headline or description without the restricted phrase.",
  },
  "BRAND-003": {
    title: "Your brand name looks misspelled",
    whatWeFound: "A word in the ad copy is very close to your brand name, but spelled differently.",
    whyItMatters: "Typos in your brand name look unprofessional and reduce shopper trust.",
    howToFix: "Check the spelling and replace it with your exact brand name.",
  },
  "BRAND-004": {
    title: "Your ad showed for a competitor search",
    whatWeFound: "A matched search term includes a competitor's brand name.",
    whyItMatters: "Showing on competitor searches can drive low-intent clicks if not intentional.",
    howToFix: "Add the competitor term as a negative keyword if you don't want to bid on it.",
  },
  "POL-001": {
    title: "A headline is too long for Google Ads",
    whatWeFound: "One of your headlines exceeds the 30-character limit.",
    whyItMatters: "Oversized headlines get truncated or rejected by Google Ads.",
    howToFix: "Shorten the headline to 30 characters or fewer.",
  },
  "POL-002": {
    title: "A description is too long for Google Ads",
    whatWeFound: "One of your descriptions exceeds the 90-character limit.",
    whyItMatters: "Oversized descriptions can be cut off or disapproved.",
    howToFix: "Trim the description to 90 characters or fewer.",
  },
  "POL-003": {
    title: "Ad makes a bold claim not backed up on the page",
    whatWeFound: "The ad uses a superlative (like 'best' or 'guaranteed') that isn't on the landing page.",
    whyItMatters: "Unsubstantiated claims can violate advertising standards and erode trust.",
    howToFix: "Remove the superlative or add clear supporting copy to the landing page.",
  },
  "POL-004": {
    title: "Ad uses excessive ALL CAPS or exclamation marks",
    whatWeFound: "The ad contains all-caps words or multiple exclamation marks.",
    whyItMatters: "Google Ads editorial policy restricts gimmicky capitalization and punctuation.",
    howToFix: "Switch to normal title or sentence case and use at most one exclamation mark.",
  },
  "POL-005": {
    title: "Two headlines say nearly the same thing",
    whatWeFound: "The ad has duplicate or near-duplicate headlines.",
    whyItMatters: "Repeating headlines wastes valuable ad space and reduces ad strength.",
    howToFix: "Rewrite one of the headlines to highlight a different benefit or offer.",
  },
  "GRD-001": {
    title: "Price or discount in the ad doesn't match the page",
    whatWeFound: "A price or percentage in the ad copy was not found on the landing page.",
    whyItMatters: "Mismatched prices or discounts mislead shoppers and can cause ad disapprovals.",
    howToFix: "Update the ad copy or landing page so the price or discount matches.",
  },
  "GRD-002": {
    title: "Ad promises an offer not shown on the page",
    whatWeFound: "The ad mentions an offer (like free shipping or a sale) that isn't on the landing page.",
    whyItMatters: "Shoppers who don't see the promised offer immediately are likely to bounce.",
    howToFix: "Remove the offer from the ad or make sure it is clearly visible on the page.",
  },
  "GRD-003": {
    title: "Landing page is missing a required disclaimer",
    whatWeFound: "The page does not include the required legal disclaimer for this category.",
    whyItMatters: "Missing disclaimers in regulated categories can lead to compliance violations.",
    howToFix: "Add the required disclaimer text to the landing page.",
  },
  "GRD-004": {
    title: "Ad copy and landing page don't seem to match",
    whatWeFound: "The keywords in the ad have very little overlap with the landing page text.",
    whyItMatters: "Low relevance between ad and page hurts Quality Score and conversion rates.",
    howToFix: "Align the ad copy with the page content or link to a more relevant page.",
  },
  "GRD-005": {
    title: "Search term and landing page don't seem to match",
    whatWeFound: "The search query that triggered this ad has low overlap with the landing page.",
    whyItMatters: "AI Max expansion may be matching unrelated searches to this page.",
    howToFix: "Add the search term as a negative keyword or route it to a better-matching page.",
  },
};

export function getRuleContent(
  ruleId: string,
  fallbackMessage: string,
  fallbackFix: string | null
): RuleContent {
  return (
    RULES_CONTENT[ruleId] ?? {
      title: fallbackMessage,
      whatWeFound: fallbackMessage,
      whyItMatters: "Review this item to ensure it meets your brand and campaign standards.",
      howToFix: fallbackFix ?? "Review and update the affected ad or landing page.",
    }
  );
}
