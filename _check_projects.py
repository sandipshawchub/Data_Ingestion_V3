import asyncio, asyncpg

async def main():
    conn = await asyncpg.connect("postgresql://postgres:root@localhost:5432/DataIngestion")
    rows = await conn.fetch("SELECT project_id, project_name, org_id FROM projects")
    print(f"Projects ({len(rows)}):")
    for r in rows:
        print(f"  {dict(r)}")
    rows2 = await conn.fetch("SELECT org_id, org_name FROM orgs")
    print(f"Orgs ({len(rows2)}):")
    for r in rows2:
        print(f"  {dict(r)}")
    await conn.close()

asyncio.run(main())
