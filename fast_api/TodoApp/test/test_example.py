import pytest




def test_equal_or_not_equal():
    assert 3 == 3
    assert 3 != 1

def test_is_instance():
    assert isinstance("Hello", str)
    assert not isinstance(3, str)

def test_boolean():
    validation = True
    assert validation is True
    assert("Hello" == "Hello") is True

def test_type():
    assert type(3) == int
    assert type("Hello") == str

def test_greater_and_less_than():
    assert 3 > 2
    assert 2 < 3
    assert 3 >= 3
    assert 2 <= 3

def test_list():
    my_list = [1, 2, 3]
    assert len(my_list) == 3
    assert my_list[0] == 1
    assert my_list[1] == 2
    assert my_list[2] == 3


class student:
    def __init__(self, first_name: str, last_name: str, major: str, years: int):
        self.first_name = first_name
        self.last_name = last_name
        self.major = major
        self.years = years

@pytest.fixture
def default_employee():
    return student("John", "Doe", "Computer Science", 2)


def test_person_initialization(default_employee):
    p = default_employee
    assert p.first_name == "John"
    assert p.last_name == "Doe"
    assert p.major == "Computer Science"
    assert p.years == 2
