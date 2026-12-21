/** The notice Wizards' Fan Content Policy asks every fan project to show, and Scryfall's credit. On every page. */
export function Notices() {
  return (
    <footer className="border-t px-4 py-4 text-xs leading-relaxed text-muted-foreground md:px-6">
      <p>
        One Shot is unofficial Fan Content permitted under the Fan Content Policy. Not approved/endorsed by Wizards. Portions of the materials used are property of Wizards of the
        Coast. ©Wizards of the Coast LLC.
      </p>
      <p>Card data and images come from Scryfall. One Shot is not produced by or endorsed by Scryfall. Building, auditing and playtesting are free and need no account.</p>
    </footer>
  )
}
