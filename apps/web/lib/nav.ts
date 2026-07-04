import {
  LayoutDashboard,
  UploadCloud,
  PhoneCall,
  Route,
  Wallet,
  Building2,
  type LucideIcon,
} from "lucide-react";

export type NavItem = {
  href: string;
  label: string;
  icon: LucideIcon;
};

export const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/carriers", label: "Operadoras", icon: Building2 },
  { href: "/upload", label: "Upload", icon: UploadCloud },
  { href: "/calls", label: "Chamadas", icon: PhoneCall },
  { href: "/routing", label: "Roteamento", icon: Route },
  { href: "/billing", label: "Billing", icon: Wallet },
];
