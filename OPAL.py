import openmc
'''
Данная программа создает модель Открытого Австралийского Легководного реактора OPAL в open mc. все данные по геометрии взяты из открытых источников, в частности
с ansto.gov.au (официальны сайт ANSTO (Australian Nuclear Science and Technology Organisation)). Программа создает все необходимые материалы, геометрию активной зоны,
ее окружение, регулирующие стержни и пр. По завершении материалы и геометрия экспортируются в отдельные файлы. Создаются файлы с сечениями реактора в различных плоскостях
для отображения содержимого. 
'''



# МАТЕРИАЛЫ



# 1)Топливо (U3Si2 с алюминием)


# Стандартное топливо (более высокое обогащение)
standard_fuel = openmc.Material(name="Standard U3Si2-Al Fuel")
standard_fuel.set_density('g/cm3', 6.4820)  # Плотность по Table 6
standard_fuel.add_nuclide('U234', 0.001124, 'wo')   # 0.1124%
standard_fuel.add_nuclide('U235', 0.14588,  'wo')   # 14.588%
standard_fuel.add_nuclide('U236', 0.001520, 'wo')   # 0.1520%
standard_fuel.add_nuclide('U238', 0.58766,  'wo')   # 58.766%
standard_fuel.add_element('Al',    0.20325, 'wo')   # 20.325%
standard_fuel.add_element('Si',    0.059969, 'wo')  # 5.9969%

# Топливо с 212 г урана (низшее обогащение — тип 1)
type1_fuel = openmc.Material(name="Type 1 U3Si2-Al Fuel")
type1_fuel.set_density('g/cm3', 4.297)
type1_fuel.add_nuclide('U234', 0.000737, 'wo')   # 0.0737%
type1_fuel.add_nuclide('U235', 0.094962, 'wo')   # 9.4962%
type1_fuel.add_nuclide('U236', 0.000997, 'wo')   # 0.0997%
type1_fuel.add_nuclide('U238', 0.38602,  'wo')   # 38.602%
type1_fuel.add_element('Al',    0.47697, 'wo')   # 47.697%
type1_fuel.add_element('Si',    0.039322, 'wo')  # 3.9322%

# Топливо с промежуточным обогащением — тип 2
type2_fuel = openmc.Material(name="Type 2 U3Si2-Al Fuel")
type2_fuel.set_density('g/cm3', 5.7187)  # Плотность по Table 5
type2_fuel.add_nuclide('U234', 0.001012, 'wo')   # 0.1012%
type2_fuel.add_nuclide('U235', 0.13085,  'wo')   # 13.085%
type2_fuel.add_nuclide('U236', 0.001368, 'wo')   # 0.1368%
type2_fuel.add_nuclide('U238', 0.52928,  'wo')   # 52.928%
type2_fuel.add_element('Al',    0.28281, 'wo')   # 28.281%
type2_fuel.add_element('Si',    0.053968, 'wo')  # 5.3968%


# 2) Оболочка (сплав Al6061)
clad = openmc.Material(name="Al6061 cladding")
clad.set_density('g/cm3', 2.71)
clad.add_element('Al', 0.9751)
clad.add_element('Mg', 0.0085)
clad.add_element('Si', 0.0063)
clad.add_element('Fe', 0.0058)

# Альтернативный экземпляр оболочки (для пластин)
clad_plate = openmc.Material(name="Al6061 cladding")
clad_plate.set_density('g/cm3', 2.711)
clad_plate.add_element('Al', 0.9751)
clad_plate.add_element('Mg', 0.0085)
clad_plate.add_element('Si', 0.0063)
clad_plate.add_element('Fe', 0.0058)


# отражатель(тяжелая вода) и охладитель(легкая вода)


# Лёгкая вода (H2O)
water = openmc.Material(name="Light water")
water.set_density('g/cm3', 0.99837)
water.add_nuclide('H1', 2)
water.add_nuclide('O16', 1)
water.add_s_alpha_beta('c_H_in_H2O')

# Тяжёлая вода (D2O)
d2o = openmc.Material(name="Heavy Water")
d2o.set_density('g/cm3', 1.105)
d2o.add_nuclide('H2', 2)
d2o.add_nuclide('O16', 1)
d2o.add_s_alpha_beta('c_D_in_D2O')


# структурные материалы(оболочки и некоторые поглотители)

# Кадмий (Cd) — эффективный поглотитель нейтронов
cd = openmc.Material(name="Cadmium")
cd.set_density('g/cm3', 8.65)
cd.add_element('Cd', 1.0, 'wo')

# Гафний (Hf) — также используется как поглотитель
hafnium = openmc.Material(name="Hafnium")
hafnium.set_density("g/cm3", 12.9)
hafnium.add_element("Hf", 1.0)

# Циркалой-4 (оболочка)
zircaloy = openmc.Material(name="Zircaloy-4")
zircaloy.set_density("g/cm3", 6.55)
zircaloy.add_element("Zr", 0.981895)
zircaloy.add_element("Sn", 0.0129)
zircaloy.add_element("Fe", 0.00225)
zircaloy.add_element("Cr", 0.00115)


# Сборк всех материалов
materials = openmc.Materials([
    standard_fuel, type1_fuel, type2_fuel,
    clad, clad_plate,
    water, d2o,
    cd, hafnium, zircaloy
])



# функция make_fuel_plate
# Создаёт топливную пластину (fuel meat + алюминиевая оболочка) и, при
# необходимости, добавляет две кадмиевые проволоки-поглотителя, т.к. они не везде нужны
#
# Аргументы
# ---------
# plate_id : int      — порядковый номер пластины (0…20), т.к. их 20 в одном прямоугольнике
# x0, y0, z0 : float  — координаты центра пластины (см)
# fuel_type : openmc.Material
#                        — материал топлива; по умолчанию стандартное U3Si2-Al
#
# Возврат
# -------
# list[openmc.Cell] : ячейки OpenMC (топливо, оболочка, + кадмий при наличии)

def make_fuel_plate(plate_id, x0, y0, z0, fuel_type=standard_fuel):

    #1. Геометрические параметры пластины
    if plate_id in (0, 20):                        # «крышечные» пластины
        clad_thk, total_h, active_offset, z_cal = 0.0445, 82.5, 14.8, 0.0
    else:                                          # внутренние пластины
        clad_thk, total_h, active_offset, z_cal = 0.0370, 65.5,  2.0, 12.5
    meat_thk, plate_w, meat_w, active_h = 0.061, 7.5, 6.5, 61.5

    # 2. Граничные плоскости алюминиевой оболочки
    x1 = openmc.XPlane(x0=x0 - (meat_thk/2 + clad_thk))
    x2 = openmc.XPlane(x0=x0 + (meat_thk/2 + clad_thk))
    y1 = openmc.YPlane(y0=y0 - plate_w/2)
    y2 = openmc.YPlane(y0=y0 + plate_w/2)
    z1 = openmc.ZPlane(z0=z0 + z_cal)
    z2 = openmc.ZPlane(z0=z0 + total_h + z_cal)

    #3. Граничные плоскости топливa
    fx1 = openmc.XPlane(x0=x0 - meat_thk/2)
    fx2 = openmc.XPlane(x0=x0 + meat_thk/2)
    fy1 = openmc.YPlane(y0=y0 - meat_w/2)
    fy2 = openmc.YPlane(y0=y0 + meat_w/2)
    za  = openmc.ZPlane(z0=z0 + active_offset + z_cal)
    zb  = openmc.ZPlane(z0=z0 + active_offset + active_h + z_cal)

    #4. Регионы топлива и обкладки
    fuel_region =  +fx1 & -fx2 & +fy1 & -fy2 & +za & -zb
    clad_region = (+x1 & -x2 & +y1 & -y2 & +z1 & -z2) & ~fuel_region

    #5. Базовые ячейки (топливо + оболочка)
    fuel_cell = openmc.Cell(fill=fuel_type, region=fuel_region)
    clad_cell = openmc.Cell(fill=clad_plate, region=clad_region)
    cells = [fuel_cell, clad_cell]

    #6. Кадмиевые проволоки-поглотители (для нечётных внутренних пластин)
    if fuel_type is not type1_fuel and plate_id % 2 == 1:

        cd_radius   = 0.025   # 0.5 мм диаметр ⇒ r = 0.25 мм (подробнее см документацию)
        cd_length   = 30.8    # 308 мм
        cd_z_start  = z0 + active_offset + 18.4  # 123 мм от низа активной зоны
        groove_r    = cd_radius + 0.005          # Радиус паза (зазор 0.05 мм)

        groove_regions_to_remove = []
        cd_regions               = []

        for y_sign in (-1, 1):                  # левая и правая проволока
            y_pos = y0 + y_sign * (plate_w/2 - cd_radius)

            #  паз (пол-цилиндр) в оболочке
            groove_cyl = openmc.ZCylinder(x0=x0, y0=y_pos, r=groove_r)
            if y_sign == -1:                    # левая сторона (y < y_pos)
                groove_region = -groove_cyl & +openmc.YPlane(y0=y_pos)
            else:                               # правая сторона (y > y_pos)
                groove_region = -groove_cyl & -openmc.YPlane(y0=y_pos)
            groove_region &= (+openmc.ZPlane(z0=z0) & -openmc.ZPlane(z0=z0 + total_h))
            groove_regions_to_remove.append(groove_region)

            # кадмиевая проволока
            cd_cyl = openmc.ZCylinder(x0=x0, y0=y_pos, r=cd_radius)
            cd_region = (-cd_cyl & 
                         +openmc.ZPlane(z0=cd_z_start) &
                         -openmc.ZPlane(z0=cd_z_start + cd_length))
            cd_regions.append(cd_region)
            cells.append(openmc.Cell(fill=cd, region=cd_region))

        # вырезаем оба паза и оба цилиндра
        grooves_union = groove_regions_to_remove[0] | groove_regions_to_remove[1]
        cds_union     = cd_regions[0]           | cd_regions[1]
        clad_cell.region = clad_region & ~grooves_union & ~cds_union

    return cells



def make_fuel_plate_rotated(plate_id, x0, y0, z0, fuel_type=standard_fuel):
    """Создаёт вертикально ориентированную топливную пластину (толщина по Y, ширина по X)."""

    #ПАРАМЕТРЫ ПЛАСТИНЫ
    if plate_id in (0, 20):
        clad_thk     = 0.0445   # Толщина оболочки
        total_h      = 82.5     # Полная высота
        active_offset = 14.8
        z_cal        = 0
    else:
        clad_thk     = 0.037
        total_h      = 65.5
        active_offset = 2.0
        z_cal        = 12.5

    meat_thk = 0.061            # Толщина топливного мяса (по Y)
    plate_w  = 7.5              # Ширина пластины (по X)
    meat_w   = 6.5              # Ширина мяса (по X)
    active_h = 61.5             # Высота активной зоны (по Z)

    #ПЛОСКОСТИ ОБОЛОЧКИ
    y1 = openmc.YPlane(y0=y0 - (meat_thk / 2 + clad_thk))
    y2 = openmc.YPlane(y0=y0 + (meat_thk / 2 + clad_thk))
    x1 = openmc.XPlane(x0=x0 - plate_w / 2)
    x2 = openmc.XPlane(x0=x0 + plate_w / 2)
    z1 = openmc.ZPlane(z0=z0 + z_cal)
    z2 = openmc.ZPlane(z0=z0 + total_h + z_cal)

    #ПЛОСКОСТИ ТОПЛИВA
    fy1 = openmc.YPlane(y0=y0 - meat_thk / 2)
    fy2 = openmc.YPlane(y0=y0 + meat_thk / 2)
    fx1 = openmc.XPlane(x0=x0 - meat_w / 2)
    fx2 = openmc.XPlane(x0=x0 + meat_w / 2)
    za  = openmc.ZPlane(z0=z0 + active_offset + z_cal)
    zb  = openmc.ZPlane(z0=z0 + active_offset + active_h + z_cal)

    #ОБЛАСТИ
    fuel_region = +fy1 & -fy2 & +fx1 & -fx2 & +za & -zb
    clad_region = (+y1 & -y2 & +x1 & -x2 & +z1 & -z2) & ~fuel_region

    #ЯЧЕЙКИ
    fuel_cell = openmc.Cell(fill=fuel_type, region=fuel_region)
    clad_cell = openmc.Cell(fill=clad_plate, region=clad_region)
    cells = [fuel_cell, clad_cell]

    #ДОБАВЛЕНИЕ КАДМИЕВЫХ ПРОВОЛОК
    if fuel_type != type1_fuel and plate_id % 2 == 1:
        cd_radius    = 0.025
        cd_length    = 30.8
        cd_z_start   = z0 + active_offset + 18.4
        groove_radius = cd_radius + 0.005

        for x_sign in [-1, 1]:
            x_pos_cd = x0 + x_sign * (plate_w / 2 - cd_radius)

            #Паз в оболочке
            groove_cyl = openmc.ZCylinder(x0=x_pos_cd, y0=y0, r=groove_radius)
            cut_plane  = openmc.XPlane(x0=x_pos_cd)
            groove_region = -groove_cyl & (+cut_plane if x_sign == -1 else -cut_plane)
            groove_region &= +z1 & -z2
            clad_region &= ~groove_region

            #Кадмиевая проволок
            cd_cyl = openmc.ZCylinder(x0=x_pos_cd, y0=y0, r=cd_radius)
            cd_region = -cd_cyl & +openmc.ZPlane(z0=cd_z_start) & -openmc.ZPlane(z0=cd_z_start + cd_length)
            cells.append(openmc.Cell(fill=cd, region=cd_region))

        # Обновление оболочки
        clad_cell.region = clad_region & ~cd_region

    return cells


# Функция сборки ячеек топливной сборки с учётом смещений и поворота
def make_fuel_assembly_cells(assembly_id, offset=(0., 0., 0.), fuel_type=standard_fuel, rotate=0):
    # ргументы функции make_fuel_assembly_cells
    # assembly_id : str
    #     Уникальный идентификатор топливной сборки (используется для наименования ячеек).
    # offset : tuple(float, float, float), optional
    #     Смещение всей сборки по координатам X, Y, Z. По умолчанию (0., 0., 0.).
    # fuel_type : openmc.Material or list, optional
    #     Тип топлива или набор материалов для создания топливных пластин. По умолчанию используется стандартное топливо (standard_fuel).
    # rotate : int, optional
    #     Угол поворота сборки. 0 — стандартная ориентация (пластины вдоль оси X), 90 — поворот на 90° (вдоль оси Y).

    dx, dy, dz = offset
    pitch = 0.335  # 0.061 + 2*0.037 + 0.245

    #Основные параметры геометрии сборки
    fuel_box_width       = 8.05
    fuel_box_height      = 104.5
    side_plate_thickness = 0.5
    end_h, end_w, end_r  = 14.5, 6.9, 3.0
    conn_t               = 0.5

    cells = []

    if rotate == 0:
        #Координаты для стенки/водяного объёма
        x_min, x_max = 0.0, 21 * pitch + 2 * side_plate_thickness
        y_min, y_max = -fuel_box_width / 2, fuel_box_width / 2
        z_min, z_max = 0.0, fuel_box_height

        #Создание топливных пластин
        for i in range(21):
            x_pos = 0.7 + i * pitch + dx
            y_pos = 0.0 + dy
            z_pos = 15.8 + dz
            cells.extend(make_fuel_plate(i, x_pos, y_pos, z_pos, fuel_type=fuel_type))

        #Смещения для стенок и воды
        x_min_o, x_max_o = x_min + dx, x_max + dx
        y_min_o, y_max_o = y_min + dy, y_max + dy
        z_min_o, z_max_o = z_min + dz, z_max + dz

    else:
        #Координаты при повороте на 90°
        x_min, x_max = -fuel_box_width / 2, fuel_box_width / 2
        y_min, y_max = 0.0, 21 * pitch + 2 * side_plate_thickness
        z_min, z_max = 0.0, fuel_box_height

        #Создание повернутых пластин
        for i in range(21):
            y_pos = 0.7 + i * pitch + dy
            x_pos = 0.0 + dx
            z_pos = 15.8 + dz
            cells.extend(make_fuel_plate_rotated(i, x_pos, y_pos, z_pos, fuel_type=fuel_type))

        #Смещения для стенок и воды
        x_min_o, x_max_o = x_min + dx, x_max + dx
        y_min_o, y_max_o = y_min + dy, y_max + dy
        z_min_o, z_max_o = z_min + dz, z_max + dz

    #Стенки из оболочки
    left   = (+openmc.XPlane(x0=x_min_o)                    & -openmc.XPlane(x0=x_min_o + side_plate_thickness)
              & +openmc.YPlane(y0=y_min_o)                  & -openmc.YPlane(y0=y_max_o)
              & +openmc.ZPlane(z0=z_min_o)                  & -openmc.ZPlane(z0=z_max_o))
    right  = (+openmc.XPlane(x0=x_max_o - side_plate_thickness) & -openmc.XPlane(x0=x_max_o)
              & +openmc.YPlane(y0=y_min_o)                      & -openmc.YPlane(y0=y_max_o)
              & +openmc.ZPlane(z0=z_min_o)                      & -openmc.ZPlane(z0=z_max_o))
    front  = (+openmc.XPlane(x0=x_min_o)                    & -openmc.XPlane(x0=x_max_o)
              & +openmc.YPlane(y0=y_min_o)                  & -openmc.YPlane(y0=y_min_o + side_plate_thickness)
              & +openmc.ZPlane(z0=z_min_o)                  & -openmc.ZPlane(z0=z_max_o))
    back   = (+openmc.XPlane(x0=x_min_o)                    & -openmc.XPlane(x0=x_max_o)
              & +openmc.YPlane(y0=y_max_o - side_plate_thickness) & -openmc.YPlane(y0=y_max_o)
              & +openmc.ZPlane(z0=z_min_o)                  & -openmc.ZPlane(z0=z_max_o))

    #Вода внутри коробки
    water_region = (+openmc.XPlane(x0=x_min_o + side_plate_thickness) & -openmc.XPlane(x0=x_max_o - side_plate_thickness)
                    & +openmc.YPlane(y0=y_min_o + side_plate_thickness) & -openmc.YPlane(y0=y_max_o - side_plate_thickness)
                    & +openmc.ZPlane(z0=z_min_o)                        & -openmc.ZPlane(z0=z_max_o))

#    конец коробки и коннектор
    zb_bot = dz - end_h - conn_t
    zb_top = dz - conn_t

    if rotate == 0:
        endbox_x_center = (x_max_o + x_min_o) / 2
        x1, x2 = openmc.XPlane(x0=endbox_x_center - end_w / 2), openmc.XPlane(x0=endbox_x_center + end_w / 2)
        y1, y2 = openmc.YPlane(y0=dy - end_w / 2),              openmc.YPlane(y0=dy + end_w / 2)
        cyl    = openmc.ZCylinder(x0=endbox_x_center, y0=dy, r=end_r)
    else:
        endbox_y_center = (y_max_o + y_min_o) / 2
        x1, x2 = openmc.XPlane(x0=dx - end_w / 2),              openmc.XPlane(x0=dx + end_w / 2)
        y1, y2 = openmc.YPlane(y0=endbox_y_center - end_w / 2), openmc.YPlane(y0=endbox_y_center + end_w / 2)
        cyl    = openmc.ZCylinder(x0=dx, y0=endbox_y_center, r=end_r)

    end_shell = (+x1 & -x2 & +y1 & -y2 & +openmc.ZPlane(z0=zb_bot) & -openmc.ZPlane(z0=zb_top) & ~-cyl)
    end_water = (-cyl & +openmc.ZPlane(z0=zb_bot) & -openmc.ZPlane(z0=zb_top))

    conn_plate = (+openmc.XPlane(x0=x_min_o) & -openmc.XPlane(x0=x_max_o)
                  & +openmc.YPlane(y0=y_min_o) & -openmc.YPlane(y0=y_max_o)
                  & +openmc.ZPlane(z0=zb_top) & -openmc.ZPlane(z0=dz) & ~-cyl)

    conn_hole  = (-cyl & +openmc.ZPlane(z0=zb_top) & -openmc.ZPlane(z0=dz))

    # Сборка всхе ячеек.
    if rotate==90:
        cells += [
            openmc.Cell(name=f"{assembly_id}_Left",           fill=clad,  region=left),
            openmc.Cell(name=f"{assembly_id}_Right",          fill=clad,  region=right),
            openmc.Cell(name=f"{assembly_id}_Front",          fill=water,  region=front),
            openmc.Cell(name=f"{assembly_id}_Back",           fill=water,  region=back),
            openmc.Cell(name=f"{assembly_id}_CoreWater",      fill=water, region=water_region),
            openmc.Cell(name=f"{assembly_id}_EndboxShell",    fill=clad,  region=end_shell),
            openmc.Cell(name=f"{assembly_id}_EndboxWater",    fill=water, region=end_water),
            openmc.Cell(name=f"{assembly_id}_ConnectorPlate", fill=clad,  region=conn_plate),
            openmc.Cell(name=f"{assembly_id}_ConnectorHole",  fill=water, region=conn_hole),
        ]
    else:
        cells += [
                openmc.Cell(name=f"{assembly_id}_Left",           fill=water,  region=left),
                openmc.Cell(name=f"{assembly_id}_Right",          fill=water,  region=right),
                openmc.Cell(name=f"{assembly_id}_Front",          fill=clad,  region=front),
                openmc.Cell(name=f"{assembly_id}_Back",           fill=clad,  region=back),
                openmc.Cell(name=f"{assembly_id}_CoreWater",      fill=water, region=water_region),
                openmc.Cell(name=f"{assembly_id}_EndboxShell",    fill=clad,  region=end_shell),
                openmc.Cell(name=f"{assembly_id}_EndboxWater",    fill=water, region=end_water),
                openmc.Cell(name=f"{assembly_id}_ConnectorPlate", fill=clad,  region=conn_plate),
                openmc.Cell(name=f"{assembly_id}_ConnectorHole",  fill=water, region=conn_hole),
            ]
    return cells

def build_control_rod(rod_type, position=(0., 0.), withdraw_percent=100):
    """функция  build_control_rod оздает стержень управления с follower в соответствии с OPAL.
    
    Параметры:
        rod_type: "CR1-CR4" (боковые) или "CR5" (центральный крестообразный)
        position: (x, y) — позиция стержня в см
        withdraw_percent: процент извлечения стержня (0.0 — полностью вставлен, 100.0 — полностью извлечен)
    
    Возвращает:
        list: Список ячеек, создающих геометрию стержня управления
    """
    cells = []
    x_center, y_center = position
    
    # Общие параметры геометрии
    rod_height = 63.5  # 635 мм
    follower_diameter = 1.62  # 16.2 мм
    follower_length = 31.75  # 317.5 мм (высота follower)
    clad_thickness = 0.15  # 1.5 мм
    
    core_top = core_height-10  # Параметр, определяющий верх активной зоны
    z_offset = core_top - rod_height * (1 - withdraw_percent / 100)  # Смещение по оси Z для моделирования извлечения

    # 1. Создает follower (цилиндр из Zircaloy-4 внизу стержня)
    follower_cyl = openmc.ZCylinder(
        x0=x_center, 
        y0=y_center, 
        r=follower_diameter / 2,
        boundary_type="reflective"
    )
    follower_region = (
        -follower_cyl & 
        +openmc.ZPlane(z0=z_offset - follower_length) & 
        -openmc.ZPlane(z0=z_offset)
    )
    follower_cell = openmc.Cell(
        name=f"{rod_type} Follower",
        fill=zircaloy,
        region=follower_region
    )
    cells.append(follower_cell)
    
    # 2. Создаем поглощающую часть (Hf) и оболочку для различных типов стержней
    if rod_type == "CR5":
        # Крестообразный центральный стержень (две пластины)
        for width, thickness in [(5.7, 0.6), (0.6, 5.7)]:
            absorber_region = (
                +openmc.XPlane(x_center - width / 2) & 
                -openmc.XPlane(x_center + width / 2) &
                +openmc.YPlane(y_center - thickness / 2) & 
                -openmc.YPlane(y_center + thickness / 2) &
                +openmc.ZPlane(z0=z_offset) & 
                -openmc.ZPlane(z0=z_offset + rod_height)
            )
            clad_region = (
                +openmc.XPlane(x_center - width / 2 - clad_thickness) & 
                -openmc.XPlane(x_center + width / 2 + clad_thickness) &
                +openmc.YPlane(y_center - thickness / 2 - clad_thickness) & 
                -openmc.YPlane(y_center + thickness / 2 + clad_thickness) &
                +openmc.ZPlane(z0=z_offset) & 
                -openmc.ZPlane(z0=z_offset + rod_height) &
                ~absorber_region
            )
            
            cells.extend([
                openmc.Cell(
                    name=f"{rod_type} Absorber Plate",
                    fill=hafnium,
                    region=absorber_region
                ),
                openmc.Cell(
                    name=f"{rod_type} Cladding",
                    fill=zircaloy,
                    region=clad_region
                )
            ])
    elif rod_type in ["CR2", "CR3"]:
        # Боковые стержни CR2, CR3 (плоские пластины)
        width = 12.6  # 126 мм
        thickness = 0.6  # 6 мм
        
        absorber_region = (
            +openmc.XPlane(x_center - width / 2) & 
            -openmc.XPlane(x_center + width / 2) &
            +openmc.YPlane(y_center - thickness / 2) & 
            -openmc.YPlane(y_center + thickness / 2) &
            +openmc.ZPlane(z0=z_offset) & 
            -openmc.ZPlane(z0=z_offset + rod_height)
        )
        clad_region = (
            +openmc.XPlane(x_center - width / 2 - clad_thickness) & 
            -openmc.XPlane(x_center + width / 2 + clad_thickness) &
            +openmc.YPlane(y_center - thickness / 2 - clad_thickness) & 
            -openmc.YPlane(y_center + thickness / 2 + clad_thickness) &
            +openmc.ZPlane(z0=z_offset) & 
            -openmc.ZPlane(z0=z_offset + rod_height) &
            ~absorber_region
        )
        
        cells.extend([
            openmc.Cell(
                name=f"{rod_type} Absorber",
                fill=hafnium,
                region=absorber_region
            ),
            openmc.Cell(
                name=f"{rod_type} Cladding",
                fill=zircaloy,
                region=clad_region
            )
        ])
    else:
        # Боковые стержни CR1, CR4 (плоские пластины)
        width = 0.6  # 126 мм
        thickness = 12.6  # 6 мм
        
        absorber_region = (
            +openmc.XPlane(x_center - width / 2) & 
            -openmc.XPlane(x_center + width / 2) &
            +openmc.YPlane(y_center - thickness / 2) & 
            -openmc.YPlane(y_center + thickness / 2) &
            +openmc.ZPlane(z0=z_offset) & 
            -openmc.ZPlane(z0=z_offset + rod_height)
        )
        clad_region = (
            +openmc.XPlane(x_center - width / 2 - clad_thickness) & 
            -openmc.XPlane(x_center + width / 2 + clad_thickness) &
            +openmc.YPlane(y_center - thickness / 2 - clad_thickness) & 
            -openmc.YPlane(y_center + thickness / 2 + clad_thickness) &
            +openmc.ZPlane(z0=z_offset) & 
            -openmc.ZPlane(z0=z_offset + rod_height) &
            ~absorber_region
        )
        
        cells.extend([
            openmc.Cell(
                name=f"{rod_type} Absorber",
                fill=hafnium,
                region=absorber_region
            ),
            openmc.Cell(
                name=f"{rod_type} Cladding",
                fill=zircaloy,
                region=clad_region
            )
        ])
    
    return cells

# 
# Создание геометрии


# Высота стержня (мм) и активной зоны (мм)
rod_height = 63.5
core_height = 104.50

# Создаем список всех ячеек
all_cells = []

#координатыдля 4×4 решетки
assembly_pitch = 8.15  # 81.5 мм
x_center = -4.5

# Позиции для топливных сборок
assembly_positions = [
    # Ряд 1
    ("A1", (-1.5 * assembly_pitch - 0.5 + x_center, 1.5 * assembly_pitch + 1), type2_fuel, 0),
    ("B1", (-0.1 * assembly_pitch + 0.5 + x_center, assembly_pitch + 1.1), type1_fuel, 90),
    ("C1", (0.5 * assembly_pitch + 1.3 + x_center + 0.12, 1.5 * assembly_pitch + 1), type1_fuel, 0),
    ("D1", (1.5 * assembly_pitch + 5.5 + x_center + 0.12, assembly_pitch + 1.1), type2_fuel, 90),
    
    # Ряд 2
    ("A2", (-1 * assembly_pitch - 0.55 + x_center, 0.5 * assembly_pitch - 3.2), standard_fuel, 90),
    ("B2", (-0.5 * assembly_pitch - 0.29 + x_center, 0.5 * assembly_pitch + 0.8), type1_fuel, 0),
    ("C2", (assembly_pitch + 1.25 + x_center + 0.12, 0.5 * assembly_pitch - 3.2), type1_fuel, 90),
    ("D2", (1.5 * assembly_pitch + 1.5 + x_center + 0.12, 0.5 * assembly_pitch + 0.8), standard_fuel, 0),
    
    # Ряд 3
    ("A3", (-1.5 * assembly_pitch - 0.5 + x_center, -0.5 * assembly_pitch - 0.8), type2_fuel, 0),
    ("B3", (-0.1 * assembly_pitch + 0.5 + x_center, -0.5 * assembly_pitch - 4.8), type1_fuel, 90),
    ("C3", (0.5 * assembly_pitch + 1.3 + x_center + 0.12, -0.5 * assembly_pitch - 0.8), type2_fuel, 0),
    ("D3", (1.5 * assembly_pitch + 5.5 + x_center + 0.12, -0.5 * assembly_pitch - 4.8), type1_fuel, 90),
    
    # Ряд 4 (южный)
    ("A4", (-1 * assembly_pitch - 0.55 + x_center, -assembly_pitch - 9.1), type1_fuel, 90),
    ("B4", (-0.5 * assembly_pitch - 0.29 + x_center, -1.5 * assembly_pitch - 1), standard_fuel, 0),
    ("C4", (assembly_pitch + 1.25 + x_center + 0.12, -assembly_pitch - 9.1), type2_fuel, 90),
    ("D4", (1.5 * assembly_pitch + 1.5 + x_center + 0.12, -1.5 * assembly_pitch - 1), type1_fuel, 0)
]

# Позиции управляющих стержней
x_rod_0 = 0
rod_positions = {
    "CR1": (x_rod_0 + 0, 1.2 * assembly_pitch, 25),   # North
    "CR2": (x_rod_0 + -1.2 * assembly_pitch, 0, 25),  # West
    "CR3": (x_rod_0 + 1.2 * assembly_pitch, 0, 25),   # East
    "CR4": (x_rod_0 + 0, -1.2 * assembly_pitch, 25),  # South
    "CR5": (x_rod_0 + 0, 0, 0)                   # Center
}

# Добавляем управляющие стержни
for rod_id, (x, y, withdraw_percent) in rod_positions.items():
    all_cells.extend(build_control_rod(rod_id, position=(x, y), withdraw_percent=withdraw_percent))


# Добавляем все топливные сборки
for assembly_id, pos, fuel_type, rotate in assembly_positions:
    x, y = pos
    all_cells.extend(make_fuel_assembly_cells(
        assembly_id,
        fuel_type=fuel_type,
        offset=(x, y, 0),  # z=0 для базового положения
        rotate=rotate
    ))

# Размеры активной зоны и оболочек
core_size = 40.0  # см
al_thickness = 1.5
d2o_thickness = 30.0
core_height = 104.5  

# Границы по XY
x_core = core_size / 2 
x_al = x_core + al_thickness
x_d2o = x_al + d2o_thickness

z_min = 0
z_max = core_height

x_al_inner = x_core + al_thickness 
x_d2o = x_al_inner + d2o_thickness 
x_al_outer = x_d2o + al_thickness   # внешняя оболочка

# Активная зона (вода)
core_box = +openmc.XPlane(x0=-x_core) & -openmc.XPlane(x0=+x_core) & \
           +openmc.YPlane(y0=-x_core) & -openmc.YPlane(y0=+x_core) & \
           +openmc.ZPlane(z0=z_min) & -openmc.ZPlane(z0=z_max)

core_cell = openmc.Cell(name="Active Zone Water", fill=water, region=core_box)
all_cells.append(core_cell)
 
# Алюминиевая оболочка (внутреннее покрытие)
al_box = +openmc.XPlane(x0=-x_al) & -openmc.XPlane(x0=+x_al) & \
         +openmc.YPlane(y0=-x_al) & -openmc.YPlane(y0=+x_al) & \
         +openmc.ZPlane(z0=z_min) & -openmc.ZPlane(z0=z_max)

al_region = al_box & ~core_box
al_cell = openmc.Cell(name="Aluminum Shell", fill=zircaloy, region=al_region)
all_cells.append(al_cell)

# Дейтерий-оксид (D2O) (отражатель)
d2o_box = +openmc.XPlane(x0=-x_d2o) & -openmc.XPlane(x0=+x_d2o) & \
          +openmc.YPlane(y0=-x_d2o) & -openmc.YPlane(y0=+x_d2o) & \
          +openmc.ZPlane(z0=z_min + al_thickness) & -openmc.ZPlane(z0=z_max - al_thickness)

d2o_region = d2o_box & ~al_box
d2o_cell = openmc.Cell(name="Heavy Water Reflector", fill=d2o, region=d2o_region)
all_cells.append(d2o_cell)

# Внешняя алюминиевая оболочка (между D2O и бассейном)
al_outer_box = +openmc.XPlane(x0=-x_al_outer) & -openmc.XPlane(x0=+x_al_outer) & \
               +openmc.YPlane(y0=-x_al_outer) & -openmc.YPlane(y0=+x_al_outer) & \
               +openmc.ZPlane(z0=z_min) & -openmc.ZPlane(z0=z_max)

outer_al_region = al_outer_box & ~d2o_box
outer_al_cell = openmc.Cell(name="Outer Aluminum Shell", fill=zircaloy, region=outer_al_region)
all_cells.append(outer_al_cell)

# Бассейн
pool_box = +openmc.XPlane(x0=-250.0) & -openmc.XPlane(x0=+250.0) & \
           +openmc.YPlane(y0=-250.0) & -openmc.YPlane(y0=+250.0) & \
           +openmc.ZPlane(z0=z_min - 50.0) & -openmc.ZPlane(z0=z_max + 50.0)

pool_region = pool_box & ~al_outer_box
pool_cell = openmc.Cell(name="Pool Water", fill=water, region=pool_region)
all_cells.append(pool_cell)

# Нижняя крышка
bottom_lid_region = (
    +openmc.XPlane(x0=-x_al_outer) & -openmc.XPlane(x0=x_al_outer) &
    +openmc.YPlane(y0=-x_al_outer) & -openmc.YPlane(y0=x_al_outer) &
    +openmc.ZPlane(z0=z_min - al_thickness) & -openmc.ZPlane(z0=z_min)
)
bottom_lid = openmc.Cell(name="Bottom Aluminum Lid", fill=zircaloy, region=bottom_lid_region)
all_cells.append(bottom_lid)

# Верхняя крышка
top_lid_region = (
    +openmc.XPlane(x0=-x_al_outer) & -openmc.XPlane(x0=x_al_outer) &
    +openmc.YPlane(y0=-x_al_outer) & -openmc.YPlane(y0=x_al_outer) &
    +openmc.ZPlane(z0=z_max) & -openmc.ZPlane(z0=z_max + al_thickness)
)
top_lid = openmc.Cell(name="Top Aluminum Lid", fill=zircaloy, region=top_lid_region)
all_cells.append(top_lid)

# Создаем геометрические объекты
geometry = openmc.Geometry(all_cells)
geometry.export_to_xml()
# Создаем общий универсум и добавляем все ячейки
root_universe = openmc.Universe(name="Root Universe")
root_universe.add_cells(all_cells)


# ЭКСПОРТ 

# Экспорт материалов в XML
materials.export_to_xml()

# Создание и экспорт геометрии
geometry = openmc.Geometry(root_universe)
geometry.export_to_xml()

# --- Plot1 --- 
plot1 = openmc.Plot()
plot1.filename = 'rod_core_xy'
plot1.basis = 'xy'
plot1.origin = (2, 0, 50)
plot1.width = (150, 150)
plot1.pixels = (1000, 1000)
plot1.color_by = 'material'
plot1.colors = {
    standard_fuel: 'cyan',
    type2_fuel: 'yellow',
    type1_fuel: 'green',
    clad: 'gray',
    clad_plate: 'silver',
    d2o: (2, 20, 186),
    water: (70, 140, 237),
    hafnium: (210, 210, 210),
    zircaloy: (160, 160, 160),
    cd: 'red'
}

# --- Plot2 --- 
plot2 = openmc.Plot()
plot2.filename = 'rod_core_xz'
plot2.basis = 'yz'
plot2.origin = (0, 15.1, 20)
plot2.width = (150, 300)
plot2.pixels = (1000, 1000)
plot2.color_by = 'material'
plot2.colors = {
    standard_fuel: 'cyan',
    type2_fuel: 'yellow',
    type1_fuel: 'green',
    clad: 'gray',
    clad_plate: 'silver',
    d2o: (2, 20, 186),
    water: (70, 140, 237),
    hafnium: (210, 210, 210),
    zircaloy: (160, 160, 160),
    cd: 'red'
}
# Экспорт графиков
openmc.Plots([plot1, plot2]).export_to_xml()

# Генерация графики
openmc.plot_geometry()

