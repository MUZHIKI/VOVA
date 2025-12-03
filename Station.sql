-- 1. Создание таблиц
CREATE TABLE stations (
    station_code SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    inn VARCHAR(12) UNIQUE NOT NULL CHECK (char_length(inn) = 12),
    address TEXT NOT NULL
);

CREATE TABLE train_types (
    type_code SERIAL PRIMARY KEY,
    type_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE trains (
    station_code INTEGER NOT NULL,
    train_code INTEGER NOT NULL,
    type_code INTEGER NOT NULL,
    train_name VARCHAR(100) NOT NULL,
    PRIMARY KEY (station_code, train_code),
    FOREIGN KEY (station_code) REFERENCES stations(station_code) ON DELETE CASCADE,
    FOREIGN KEY (type_code) REFERENCES train_types(type_code)
);

CREATE TABLE brigades (
    brigade_code SERIAL PRIMARY KEY,
    brigade_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE positions (
    position_code SERIAL PRIMARY KEY,
    position_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE staff (
    station_code INTEGER NOT NULL,
    person_inn VARCHAR(12) NOT NULL CHECK (char_length(person_inn) = 12),
    full_name VARCHAR(200) NOT NULL,
    position_code INTEGER NOT NULL,
    brigade_code INTEGER,
    PRIMARY KEY (station_code, person_inn),
    FOREIGN KEY (station_code) REFERENCES stations(station_code) ON DELETE CASCADE,
    FOREIGN KEY (position_code) REFERENCES positions(position_code),
    FOREIGN KEY (brigade_code) REFERENCES brigades(brigade_code)
);

CREATE TABLE routes (
    route_code SERIAL PRIMARY KEY,
    owner_station_code INTEGER NOT NULL,
    train_code INTEGER NOT NULL,
    departure_station INTEGER NOT NULL,
    arrival_station INTEGER NOT NULL,
    departure_time TIME NOT NULL,
    arrival_time TIME NOT NULL,
    brigade_code INTEGER NOT NULL,
    FOREIGN KEY (owner_station_code, train_code) REFERENCES trains(station_code, train_code),
    FOREIGN KEY (departure_station) REFERENCES stations(station_code),
    FOREIGN KEY (arrival_station) REFERENCES stations(station_code),
    FOREIGN KEY (brigade_code) REFERENCES brigades(brigade_code),
    CHECK (departure_time < arrival_time)
);

CREATE TABLE route_data (
    route_code INTEGER NOT NULL,
    stop_number INTEGER NOT NULL,
    station_code INTEGER NOT NULL,
    arrival_time TIME NOT NULL,
    departure_time TIME NOT NULL,
    PRIMARY KEY (route_code, stop_number),
    FOREIGN KEY (route_code) REFERENCES routes(route_code) ON DELETE CASCADE,
    FOREIGN KEY (station_code) REFERENCES stations(station_code),
    CHECK (arrival_time <= departure_time)
);

-- 2. Создание индексов
CREATE INDEX idx_stations_inn ON stations(inn);
CREATE INDEX idx_trains_type ON trains(type_code);
CREATE INDEX idx_staff_brigade ON staff(brigade_code);
CREATE INDEX idx_routes_departure ON routes(departure_station);
CREATE INDEX idx_routes_arrival ON routes(arrival_station);
CREATE INDEX idx_route_data_station ON route_data(station_code);
CREATE INDEX idx_route_data_times ON route_data(arrival_time, departure_time);

-- 3. Создание представлений (VIEW)
-- Простое представление для поездов
CREATE VIEW trains_view AS
SELECT 
    t.station_code,
    t.train_code,
    t.train_name,
    tt.type_name
FROM trains t
JOIN train_types tt ON t.type_code = tt.type_code;

-- Представление с соединением нескольких таблиц
CREATE VIEW route_details_view AS
SELECT 
    r.route_code,
    s1.name AS departure_station_name,
    s2.name AS arrival_station_name,
    t.train_name,
    r.departure_time,
    r.arrival_time
FROM routes r
JOIN stations s1 ON r.departure_station = s1.station_code
JOIN stations s2 ON r.arrival_station = s2.station_code
JOIN trains t ON r.owner_station_code = t.station_code AND r.train_code = t.train_code;

-- Представление с GROUP BY и HAVING
CREATE VIEW stations_route_count_view AS
SELECT 
    s.station_code,
    s.name AS station_name,
    COUNT(DISTINCT r.route_code) AS route_count
FROM stations s
LEFT JOIN routes r ON s.station_code IN (r.departure_station, r.arrival_station)
GROUP BY s.station_code, s.name
HAVING COUNT(DISTINCT r.route_code) > 0;

-- 4. Создание триггеров
-- Триггер для проверки согласованности времени в route_data
CREATE OR REPLACE FUNCTION validate_route_times()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.arrival_time > NEW.departure_time THEN
        RAISE EXCEPTION 'Время прибытия не может быть позже времени отправления';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER check_route_data_times
    BEFORE INSERT OR UPDATE ON route_data
    FOR EACH ROW
    EXECUTE FUNCTION validate_route_times();

-- Триггер для автоматического обновления денормализованных данных
CREATE TABLE station_stats (
    station_code INTEGER PRIMARY KEY,
    train_count INTEGER DEFAULT 0,
    staff_count INTEGER DEFAULT 0,
    FOREIGN KEY (station_code) REFERENCES stations(station_code) ON DELETE CASCADE
);

-- Исправленная функция update_station_stats()
CREATE OR REPLACE FUNCTION update_station_stats()
RETURNS TRIGGER AS $$
BEGIN
    -- Обновление статистики поездов
    INSERT INTO station_stats (station_code, train_count)
    SELECT 
        station_code,
        COUNT(*) as train_count
    FROM trains
    WHERE station_code = NEW.station_code
    GROUP BY station_code
    ON CONFLICT (station_code) 
    DO UPDATE SET train_count = EXCLUDED.train_count;

    -- Обновление статистики персонала
    UPDATE station_stats 
    SET staff_count = (
        SELECT COUNT(*) 
        FROM staff 
        WHERE station_code = NEW.station_code
    )
    WHERE station_code = NEW.station_code;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_stats_on_train_change
    AFTER INSERT OR UPDATE OR DELETE ON trains
    FOR EACH ROW
    EXECUTE FUNCTION update_station_stats();

CREATE TRIGGER update_stats_on_staff_change
    AFTER INSERT OR UPDATE OR DELETE ON staff
    FOR EACH ROW
    EXECUTE FUNCTION update_station_stats();

-- 5. Вставка тестовых данных
INSERT INTO stations (name, inn, address) VALUES
('Московский вокзал', '123456789012', 'Москва, пл. Комсомольская, 1'),
('Киевский вокзал', '123456789013', 'Москва, пл. Киевского Вокзала, 1'),
('Ленинградский вокзал', '123456789014', 'Москва, пл. Комсомольская, 3');

INSERT INTO train_types (type_name) VALUES
('Скоростной'),
('Пассажирский'),
('Пригородный');

INSERT INTO trains (station_code, train_code, type_code, train_name) VALUES
(1, 1, 1, 'Сапсан-1'),
(1, 2, 2, 'Россия-1'),
(2, 1, 3, 'Экспресс-1');

INSERT INTO brigades (brigade_name) VALUES
('Бригада машинистов №1'),
('Обслуживающий персонал №1'),
('Техническая бригада №1');

INSERT INTO positions (position_name) VALUES
('Машинист'),
('Проводник'),
('Техник');

INSERT INTO staff (station_code, person_inn, full_name, position_code, brigade_code) VALUES
(1, '123456789044', 'Иванов Иван Иванович', 1, 1),
(1, '123456789045', 'Петров Петр Петрович', 2, 2),
(2, '123456789046', 'Сидоров Алексей Владимирович', 3, 3);

INSERT INTO routes (owner_station_code, train_code, departure_station, arrival_station, departure_time, arrival_time, brigade_code) VALUES
(1, 1, 1, 2, '08:00:00', '12:00:00', 1),
(1, 2, 1, 3, '09:00:00', '10:30:00', 2);

INSERT INTO route_data (route_code, stop_number, station_code, arrival_time, departure_time) VALUES
(1, 1, 1, '08:00:00', '08:05:00'),
(1, 2, 2, '11:55:00', '12:00:00');