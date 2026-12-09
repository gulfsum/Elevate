import { forwardRef } from "react";
// Clicks on same-site links are routed by the global handler in main.tsx.
const Link = forwardRef<HTMLAnchorElement, any>(function Link({ href, prefetch, replace, scroll, ...rest }, ref) {
  return <a ref={ref} href={typeof href === "string" ? href : href?.pathname ?? "/"} {...rest} />;
});
export default Link;
