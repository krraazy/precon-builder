import { flexRender, getCoreRowModel, useReactTable, type ColumnDef } from "@tanstack/react-table"

import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { cn } from "@/lib/utils"

/** Put `meta: { numeric: true }` on a column to right-align it, `meta: { grow: true }` on the one that takes the room. */
type Meta = { numeric?: boolean; grow?: boolean } | undefined

/** The shadcn DataTable pattern: TanStack Table drawn with shadcn's Table. `columns` and `data` must be stable. */
export function DataTable<T>({ columns, data, className }: { columns: ColumnDef<T>[]; data: T[]; className?: string }) {
  const table = useReactTable({ data, columns, getCoreRowModel: getCoreRowModel() })
  return (
    <Table className={className}>
      <TableHeader>
        {table.getHeaderGroups().map((group) => (
          <TableRow key={group.id} className="hover:bg-transparent">
            {group.headers.map((header) => (
              <TableHead
                key={header.id}
                className={cn("px-3 text-xs text-muted-foreground", (header.column.columnDef.meta as Meta)?.numeric && "text-right")}
              >
                {flexRender(header.column.columnDef.header, header.getContext())}
              </TableHead>
            ))}
          </TableRow>
        ))}
      </TableHeader>
      <TableBody>
        {table.getRowModel().rows.map((row) => (
          <TableRow key={row.id} className="hover:bg-elevated/60">
            {row.getVisibleCells().map((cell) => {
              const meta = cell.column.columnDef.meta as Meta
              return (
                <TableCell key={cell.id} className={cn("h-10 px-3 py-1.5", meta?.numeric && "text-right", meta?.grow && "w-full whitespace-normal")}>
                  {flexRender(cell.column.columnDef.cell, cell.getContext())}
                </TableCell>
              )
            })}
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
