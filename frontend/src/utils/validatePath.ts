// Utility function to validate paths
export function validatePath(path: string): boolean {
    // Normalize path for Windows and remove trailing slashes
    const normalizedPath = path.replace(/\\/g, '/').replace(//+$/, '');
    // Add your validation logic here (e.g., regex, checks)
    return normalizedPath.length > 0; // Example validation
}
