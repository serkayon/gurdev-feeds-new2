"""Database views (not created by SQLAlchemy metadata)."""

from __future__ import annotations

from sqlalchemy import text

RAW_MONITORING_ZERO_FILTER_SQL = """
NOT (
    COALESCE(conditioner_temp, 0) = 0
    AND COALESCE(bagging_temp, 0) = 0
    AND COALESCE(cooler_room_temp, 0) = 0
    AND COALESCE(room_temp, 0) = 0
    AND COALESCE(humidity, 0) = 0
    AND COALESCE(pressure_before, 0) = 0
    AND COALESCE(pressure_after, 0) = 0
    AND COALESCE(motor_speed, 0) = 0
    AND COALESCE(motor_current, 0) = 0
)
"""

_SCALED_DIV_10_SQL = """
ROUND(COALESCE({column}, 0)::numeric / 10.0, 1)::double precision
"""


def _current_switch_session_view_sql(
    schema: str,
    *,
    view_name: str,
    switch_column: str,
    data_columns: tuple[str, ...],
) -> str:
    """Rows for the active 0->1 session, plus full session through the 1->0 stop row once."""
    column_sql = ",\n                ".join(data_columns)
    outer_column_sql = ",\n            ".join(f"o.{column}" for column in data_columns)
    return f"""
        CREATE OR REPLACE VIEW {schema}.{view_name} AS
        WITH ordered AS (
            SELECT
                id,
                {column_sql},
                COALESCE({switch_column}, 0)::int AS switch_val,
                LAG(COALESCE({switch_column}, 0)::int) OVER (ORDER BY id) AS prev_switch_val
            FROM {schema}.plc_raw_data
        ),
        latest_start AS (
            SELECT MAX(id) AS start_id
            FROM ordered
            WHERE switch_val = 1 AND prev_switch_val = 0
        ),
        latest_stop AS (
            SELECT MIN(o.id) AS stop_id
            FROM ordered o
            INNER JOIN latest_start ls ON o.id > ls.start_id
            WHERE o.switch_val = 0 AND o.prev_switch_val = 1
        )
        SELECT
            o.id,
            {outer_column_sql}
        FROM ordered o
        INNER JOIN latest_start ls ON o.id >= ls.start_id
        LEFT JOIN latest_stop st ON true
        WHERE (
            st.stop_id IS NULL
        ) OR (
            st.stop_id IS NOT NULL
            AND st.stop_id = (SELECT MAX(id) FROM {schema}.plc_raw_data)
            AND o.id <= st.stop_id
        )
    """


def plc_batch_current_view_sql(schema: str) -> str:
    return _current_switch_session_view_sql(
        schema,
        view_name="plc_batch_current",
        switch_column="batch_switch",
        data_columns=(
            "batch_switch",
            "batch_product",
            "set_batch",
            "current_batch",
            "recorded_at",
            "inserted_at",
        ),
    )


def plc_process_current_view_sql(schema: str) -> str:
    return _current_switch_session_view_sql(
        schema,
        view_name="plc_process_current",
        switch_column="process_switch",
        data_columns=(
            "process_switch",
            "process_product",
            "bag_count",
            "conditioner_temp",
            "bagging_temp",
            "cooler_room_temp",
            "room_temp",
            "humidity",
            "pressure_before",
            "pressure_after",
            "motor_speed",
            "motor_current",
            "alarm_timer",
            "recorded_at",
            "inserted_at",
        ),
    )


def plc_raw_monitoring_1hr_view_sql(schema: str) -> str:
    return f"""
        CREATE OR REPLACE VIEW {schema}.plc_raw_monitoring_1hr AS
        SELECT
            id,
            ROUND(COALESCE(process_product, 0)::numeric, 2)::double precision AS process_product,
            ROUND(COALESCE(bag_count, 0)::numeric, 2)::double precision AS bag_count,
            {_SCALED_DIV_10_SQL.format(column="conditioner_temp")} AS conditioner_temp,
            {_SCALED_DIV_10_SQL.format(column="bagging_temp")} AS bagging_temp,
            {_SCALED_DIV_10_SQL.format(column="cooler_room_temp")} AS cooler_room_temp,
            {_SCALED_DIV_10_SQL.format(column="room_temp")} AS room_temp,
            {_SCALED_DIV_10_SQL.format(column="humidity")} AS humidity,
            {_SCALED_DIV_10_SQL.format(column="pressure_before")} AS pressure_before,
            {_SCALED_DIV_10_SQL.format(column="pressure_after")} AS pressure_after,
            COALESCE(motor_speed, 0)::double precision AS motor_speed,
            {_SCALED_DIV_10_SQL.format(column="motor_current")} AS motor_current,
            ROUND(COALESCE(alarm_timer, 0)::numeric, 2)::double precision AS alarm_timer,
            gateway_status,
            recorded_at,
            inserted_at
        FROM {schema}.plc_raw_data
        WHERE inserted_at >= (CURRENT_TIMESTAMP AT TIME ZONE 'UTC') - INTERVAL '1 hour'
          AND {RAW_MONITORING_ZERO_FILTER_SQL}
    """


def create_database_views(engine, schema: str) -> None:
    if engine.dialect.name != "postgresql":
        return

    with engine.begin() as conn:
        conn.execute(text(plc_batch_current_view_sql(schema)))
        conn.execute(text(plc_process_current_view_sql(schema)))
        conn.execute(text(plc_raw_monitoring_1hr_view_sql(schema)))
